import sys
import time
from pathlib import Path

import pandas as pd
import requests
from sqlalchemy import text

from data_pipeline.cache import load_json, save_json
from data_pipeline.transform import transform_pit_stop_enrichment
from data_pipeline.load import update_pit_stop_enrichment
from database.connection import get_engine


OPENF1_BASE_URL = "https://api.openf1.org/v1"
OPENF1_FIRST_SEASON = 2023
OPENF1_CACHE_DIR = Path("data") / "raw" / "openf1"


# -----------------------------
# EXTRACT
# -----------------------------

def make_openf1_request(url, params=None, timeout=30):

    max_attempts = 6

    for attempt in range(1, max_attempts + 1):

        try:

            response = requests.get(
                url,
                params=params,
                timeout=timeout
            )

            # Stay below the OpenF1 rate limit
            time.sleep(0.35)

            if response.status_code == 404:
                return []

            response.raise_for_status()
            return response.json()

        except requests.exceptions.HTTPError as error:

            if error.response is None or error.response.status_code != 429:
                raise

            if attempt == max_attempts:
                raise

            retry_after = error.response.headers.get("Retry-After")
            wait_time = 1.5

            if isinstance(retry_after, (str, int, float)):
                try:
                    wait_time = max(wait_time, float(retry_after))
                except (TypeError, ValueError):
                    pass

            time.sleep(wait_time)

        except (
            requests.exceptions.Timeout,
            requests.exceptions.ConnectionError
        ):

            if attempt == max_attempts:
                raise

            time.sleep(2 ** attempt)


def extract_openf1_sessions(year):

    cache_path = OPENF1_CACHE_DIR / f"sessions_{year}.json"

    cached_data = load_json(cache_path)

    if cached_data is not None:
        return cached_data

    try:

        sessions = make_openf1_request(
            f"{OPENF1_BASE_URL}/sessions",
            params={
                "year": year,
                "session_name": "Race"
            }
        )

        save_json(cache_path, sessions)
        return sessions

    except requests.exceptions.RequestException as error:
        raise RuntimeError(
            f"Failed to extract OpenF1 sessions for {year}"
        ) from error


def extract_openf1_session_data(session_key, include_pit=True):

    drivers_cache = OPENF1_CACHE_DIR / f"drivers_{session_key}.json"
    stints_cache = OPENF1_CACHE_DIR / f"stints_{session_key}.json"
    pit_cache = OPENF1_CACHE_DIR / f"pit_{session_key}.json"

    drivers = load_json(drivers_cache)

    if drivers is None:
        try:
            drivers = make_openf1_request(
                f"{OPENF1_BASE_URL}/drivers",
                params={"session_key": session_key}
            )
        except requests.exceptions.RequestException as error:
            raise RuntimeError(
                f"Failed to extract OpenF1 drivers for {session_key}"
            ) from error
        save_json(drivers_cache, drivers)

    stints = load_json(stints_cache)

    if stints is None:
        try:
            stints = make_openf1_request(
                f"{OPENF1_BASE_URL}/stints",
                params={"session_key": session_key}
            )
        except requests.exceptions.RequestException as error:
            raise RuntimeError(
                f"Failed to extract OpenF1 stints for {session_key}"
            ) from error
        save_json(stints_cache, stints)

    if include_pit:

        pit = load_json(pit_cache)

        if pit is None:
            try:
                pit = make_openf1_request(
                    f"{OPENF1_BASE_URL}/pit",
                    params={"session_key": session_key}
                )
            except requests.exceptions.RequestException as error:
                raise RuntimeError(
                    f"Failed to extract OpenF1 pit stops for {session_key}"
                ) from error
            save_json(pit_cache, pit)

    else:
        pit = []

    return {
        "drivers": drivers,
        "stints": stints,
        "pit": pit
    }


# -----------------------------
# MATCHING
# -----------------------------

def match_openf1_sessions(openf1_sessions, season_races):

    matches = []
    used_keys = set()

    sessions_by_date = {}

    for session in openf1_sessions:
        session_date = pd.to_datetime(session["date_start"]).date()
        sessions_by_date.setdefault(session_date, session)

    unmatched_races = []

    for race in season_races.itertuples():

        race_date = pd.to_datetime(race.race_date).date()
        session = sessions_by_date.get(race_date)

        if session is not None:
            matches.append((race.race_id, session))
            used_keys.add(session["session_key"])
        else:
            unmatched_races.append(race)

    # Fallback for night races where UTC date differs from race date
    remaining_sessions = [
        session for session in openf1_sessions
        if session["session_key"] not in used_keys
    ]

    for race in unmatched_races:

        race_date = pd.to_datetime(race.race_date).date()
        candidates = []

        for session in remaining_sessions:

            session_date = pd.to_datetime(session["date_start"]).date()
            difference = abs((session_date - race_date).days)

            if difference <= 1:
                candidates.append((difference, session))

        if candidates:
            session = min(
                candidates,
                key=lambda item: item[0]
            )[1]
            matches.append((race.race_id, session))
            remaining_sessions.remove(session)

    return matches


# -----------------------------
# PIPELINE
# -----------------------------

def run_pit_stop_enrichment(years):

    if not years:
        raise ValueError("At least one season must be provided.")

    years = sorted({
        int(year)
        for year in years
        if int(year) >= OPENF1_FIRST_SEASON
    })

    if not years:
        print(
            f"No pit stop enrichment available before "
            f"{OPENF1_FIRST_SEASON}."
        )
        return 0

    print("\n========== PIT STOP ENRICHMENT (OpenF1) ==========")
    print(f"Seasons to enrich: {len(years)}")
    print(f"First season: {years[0]}")
    print(f"Latest season: {years[-1]}")

    with get_engine().connect() as connection:

        races_df = pd.read_sql(
            text("""
                SELECT
                    race_id,
                    season,
                    round_number,
                    race_date
                FROM races
                WHERE season >= :first_season
                ORDER BY season, round_number
            """),
            connection,
            params={"first_season": years[0]}
        )

        pit_stops_df = pd.read_sql(
            text("""
                SELECT
                    ps.race_id,
                    ps.driver_id,
                    ps.lap,
                    ps.stop_number,
                    r.season
                FROM pit_stops ps
                JOIN races r
                    ON ps.race_id = r.race_id
                WHERE r.season >= :first_season
            """),
            connection,
            params={"first_season": years[0]}
        )

        drivers_df = pd.read_sql(
            text("""
                SELECT
                    driver_id,
                    code,
                    permanent_number,
                    given_name,
                    family_name
                FROM drivers
            """),
            connection
        )

    total_updated = 0

    for year in years:

        print(f"\n---------- SEASON {year} ----------")

        season_races = races_df[
            races_df["season"] == year
        ].copy()

        if season_races.empty:
            print(f"No races found for {year}.")
            continue

        try:
            openf1_sessions = extract_openf1_sessions(year)
        except Exception as error:
            print(
                f"Could not retrieve OpenF1 sessions "
                f"for {year}: {error}"
            )
            continue

        matches = match_openf1_sessions(
            openf1_sessions,
            season_races
        )

        print(f"OpenF1 race sessions matched: {len(matches)}")

        season_dfs = []

        for race_id, session in matches:

            session_key = session["session_key"]

            race_stops = pit_stops_df[
                pit_stops_df["race_id"] == race_id
            ].copy()

            if race_stops.empty:
                continue

            try:
                session_data = extract_openf1_session_data(
                    session_key,
                    include_pit=year >= 2024
                )
            except Exception as error:
                print(
                    f"Session {session_key} skipped: {error}"
                )
                continue

            enrichment_df = transform_pit_stop_enrichment(
                race_stops,
                drivers_df,
                session_data["drivers"],
                session_data["stints"],
                session_data["pit"]
            )

            if enrichment_df.empty:
                continue

            season_dfs.append(enrichment_df)

            stationary_count = int(
                enrichment_df["stationary_seconds"].notna().sum()
            )
            compound_count = int(
                enrichment_df["compound"].notna().sum()
            )

            print(
                f"Session {session_key}: "
                f"stops={len(enrichment_df)} "
                f"stationary={stationary_count} "
                f"compound={compound_count}"
            )

        if not season_dfs:
            print(f"No enrichment data available for {year}.")
            continue

        season_df = pd.concat(season_dfs, ignore_index=True)

        updated = update_pit_stop_enrichment(season_df)
        total_updated += updated

        print(f"Season {year} rows updated: {updated}")

    print("\nPIT STOP ENRICHMENT COMPLETED")
    print("Rows inserted/updated:", total_updated)

    return total_updated


def main():

    years = [int(argument) for argument in sys.argv[1:]]

    if not years:
        with get_engine().connect() as connection:
            latest_season = connection.execute(
                text("SELECT MAX(season) FROM races")
            ).scalar()

        years = list(
            range(OPENF1_FIRST_SEASON, int(latest_season) + 1)
        )

    run_pit_stop_enrichment(years)


if __name__ == "__main__":
    main()
