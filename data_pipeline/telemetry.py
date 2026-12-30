import sys

import pandas as pd
from sqlalchemy import text

from data_pipeline.cache import load_json, save_json
from data_pipeline.load import (
    get_sessions,
    load_laps,
    load_sessions
)
from data_pipeline.pit_stop_enrichment import (
    OPENF1_BASE_URL,
    OPENF1_CACHE_DIR,
    OPENF1_FIRST_SEASON,
    extract_openf1_session_data,
    extract_openf1_sessions,
    make_openf1_request,
    match_openf1_sessions
)
from data_pipeline.transform import (
    transform_laps,
    transform_sessions
)
from database.connection import get_engine


# -----------------------------
# EXTRACT
# -----------------------------

def extract_openf1_laps(session_key):

    cache_path = OPENF1_CACHE_DIR / f"laps_{session_key}.json"

    cached_data = load_json(cache_path)

    if cached_data is not None:
        return cached_data

    try:
        laps = make_openf1_request(
            f"{OPENF1_BASE_URL}/laps",
            params={"session_key": session_key}
        )
    except Exception as error:
        raise RuntimeError(
            f"Failed to extract OpenF1 laps for {session_key}"
        ) from error

    save_json(cache_path, laps)
    return laps


def extract_openf1_positions(session_key):

    cache_path = OPENF1_CACHE_DIR / f"positions_{session_key}.json"

    cached_data = load_json(cache_path)

    if cached_data is not None:
        return cached_data

    try:
        positions = make_openf1_request(
            f"{OPENF1_BASE_URL}/position",
            params={"session_key": session_key}
        )
    except Exception as error:
        raise RuntimeError(
            f"Failed to extract OpenF1 positions for {session_key}"
        ) from error

    save_json(cache_path, positions)
    return positions


# -----------------------------
# PIPELINE
# -----------------------------

def run_telemetry_pipeline(years):

    if not years:
        raise ValueError("At least one season must be provided.")

    years = sorted({
        int(year)
        for year in years
        if int(year) >= OPENF1_FIRST_SEASON
    })

    if not years:
        print(
            f"No telemetry data available before "
            f"{OPENF1_FIRST_SEASON}."
        )
        return 0

    print("\n========== TELEMETRY PIPELINE (OpenF1) ==========")
    print(f"Seasons to process: {len(years)}")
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

    total_sessions = 0
    total_laps = 0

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

        if not matches:
            continue

        sessions_df = transform_sessions(matches)
        sessions_loaded = load_sessions(sessions_df)

        print("Sessions transformed:", len(sessions_df))
        print("Sessions inserted/updated:", sessions_loaded)

        sessions_db = get_sessions()

        session_lookup = {
            int(row.session_key): (
                int(row.session_id),
                int(row.race_id)
            )
            for row in sessions_db.itertuples()
        }

        season_lap_dfs = []

        for race_id, session in matches:

            session_key = int(session["session_key"])

            if session_key not in session_lookup:
                print(
                    f"Session {session_key} skipped: "
                    "not found in sessions table."
                )
                continue

            session_id, db_race_id = session_lookup[session_key]

            try:
                session_data = extract_openf1_session_data(
                    session_key,
                    include_pit=False
                )
                openf1_laps = extract_openf1_laps(session_key)
                openf1_positions = extract_openf1_positions(
                    session_key
                )
            except Exception as error:
                print(
                    f"Session {session_key} skipped: {error}"
                )
                continue

            laps_df = transform_laps(
                openf1_laps,
                session_data["stints"],
                openf1_positions,
                drivers_df,
                session_data["drivers"],
                session_id,
                db_race_id
            )

            if laps_df.empty:
                print(
                    f"Session {session_key}: no laps transformed."
                )
                continue

            season_lap_dfs.append(laps_df)

            timed_laps = int(
                laps_df["lap_time_seconds"].notna().sum()
            )

            print(
                f"Session {session_key}: "
                f"laps={len(laps_df)} "
                f"timed={timed_laps}"
            )

        total_sessions += len(matches)

        if not season_lap_dfs:
            print(f"No lap data available for {year}.")
            continue

        season_laps_df = pd.concat(
            season_lap_dfs,
            ignore_index=True
        )

        laps_loaded = load_laps(season_laps_df)
        total_laps += len(season_laps_df)

        print(
            f"Season {year} laps transformed: "
            f"{len(season_laps_df)}"
        )
        print(
            f"Season {year} laps inserted/updated: "
            f"{laps_loaded}"
        )

    print("\nTELEMETRY PIPELINE COMPLETED")
    print("Race sessions processed:", total_sessions)
    print("Lap rows transformed:", total_laps)

    return total_laps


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

    run_telemetry_pipeline(years)


if __name__ == "__main__":
    main()
