import pandas as pd


# Stops longer than this are red flag / race suspension entries, not pit stops
MAX_PIT_STOP_SECONDS = 120



def transform_races(races, year, circuits_df):
   if not races:
    return pd.DataFrame()
   df = pd.json_normalize(races)
   df = df[['raceName', 'round', 'date', 'Circuit.circuitName', 'Circuit.circuitId']]
   df = df.rename(columns={'raceName': 'race_name', 'round': 'round_number', 'date': 'race_date', 'Circuit.circuitName':'circuit_name', 'Circuit.circuitId':'circuit_ref'})
   df['season'] = year
   df['round_number'] = df['round_number'].astype(int)
   df['race_date'] = pd.to_datetime(df['race_date'])
   assert df['race_name'].notna().all()
   assert df['circuit_name'].notna().all()
   assert df['circuit_ref'].notna().all()
   assert not df.duplicated().any()
   df = df.merge(circuits_df[["circuit_ref", "circuit_id"]],
    on="circuit_ref",
    how="left",
    validate="many_to_one"
    )

   assert df["circuit_id"].notna().all()
   return df


def transform_circuits(races):
    if not races:
        return pd.DataFrame()

    df = pd.json_normalize(races)
    df = df[['Circuit.circuitId', 'Circuit.circuitName', 'Circuit.Location.locality', 'Circuit.Location.country', 'Circuit.Location.lat', 'Circuit.Location.long']]
    df = df.rename(columns={'Circuit.circuitId': 'circuit_ref', 'Circuit.circuitName': 'circuit_name', 'Circuit.Location.locality': 'locality', 'Circuit.Location.country': 'country', 'Circuit.Location.lat': 'latitude', 'Circuit.Location.long': 'longitude'})
    assert df['circuit_ref'].notna().all()
    assert df['circuit_name'].notna().all()
    df = df.drop_duplicates(subset=['circuit_ref'])
    df['latitude'] = pd.to_numeric(df['latitude'], errors='raise')
    df['longitude'] = pd.to_numeric(df['longitude'], errors='raise')
    assert not df['circuit_ref'].duplicated().any()
    return df


def transform_drivers(results):
    if not results:
        return pd.DataFrame()

    drivers = []

    for race in results:
        for result in race["Results"]:
            drivers.append(result["Driver"])

    if not drivers:
        return pd.DataFrame()

    drivers_df = pd.DataFrame(drivers)
    drivers_df = drivers_df.drop_duplicates(subset="driverId")

    drivers_df["permanentNumber"] = (
        pd.to_numeric(drivers_df["permanentNumber"], errors="raise")
        .astype("Int64")
    )

    drivers_df["dateOfBirth"] = pd.to_datetime(
        drivers_df["dateOfBirth"], errors="raise"
    )

    assert drivers_df["driverId"].notna().all()
    assert not drivers_df["driverId"].duplicated().any()

    drivers_df = drivers_df.rename(columns={
        "driverId": "driver_id",
        "permanentNumber": "permanent_number",
        "givenName": "given_name",
        "familyName": "family_name",
        "dateOfBirth": "date_of_birth"
    })

    return drivers_df



def transform_results(results, races_df):
    if not results:
        return pd.DataFrame()

    rows = []

    # Flatten the results received from the API
    for race in results:
        for driver in race["Results"]:
            row = {
                "season": race["season"],
                "round_number": race["round"],
                "driver_id": driver["Driver"]["driverId"],
                "constructor_id": driver["Constructor"]["constructorId"],
                "grid": driver["grid"],
                "position": driver["position"],
                "points": driver["points"],
                "laps": driver["laps"],
                "status": driver["status"]
            }

            rows.append(row)

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows)

    # Convert data types
    df["season"] = pd.to_numeric(
        df["season"], errors="raise"
    ).astype(int)

    df["round_number"] = pd.to_numeric(
        df["round_number"], errors="raise"
    ).astype(int)

    df["position"] = pd.to_numeric(
        df["position"], errors="coerce"
    ).astype("Int64")

    df["grid"] = pd.to_numeric(
        df["grid"], errors="coerce"
    ).astype("Int64")

    df["points"] = pd.to_numeric(
        df["points"], errors="coerce"
    )

    df["laps"] = pd.to_numeric(
        df["laps"], errors="coerce"
    ).astype("Int64")

    # Validate required fields
    assert df["season"].notna().all()
    assert df["round_number"].notna().all()
    assert df["driver_id"].notna().all()
    assert df["constructor_id"].notna().all()

    # Historical races can contain multiple entries for one driver
    duplicate_entries = df.duplicated(
        subset=["season", "round_number", "driver_id"],
        keep=False
    )

    print("\n========== HISTORICAL MULTIPLE ENTRIES ==========")
    print(
        "Rows belonging to multiple-entry driver groups:",
        duplicate_entries.sum()
    )

    # Validate the race lookup table
    assert races_df["race_id"].notna().all()

    assert not races_df.duplicated(
        subset=["season", "round_number"]
    ).any(), "Duplicate races found in races_df!"

    # Add race_id to each result
    df = df.merge(
        races_df[["season", "round_number", "race_id"]],
        on=["season", "round_number"],
        how="left",
        validate="many_to_one"
    )

    # Ensure every result is associated with a race
    assert df["race_id"].notna().all()

    return df




def transform_constructors(results):
    if not results:
        return pd.DataFrame()

    constructors = []

    for race in results:
        for result in race["Results"]:
            constructors.append(result["Constructor"])

    if not constructors:
        return pd.DataFrame()

    constructors_df = pd.DataFrame(constructors)
    constructors_df = constructors_df.drop_duplicates(
        subset="constructorId"
    )

    assert constructors_df["constructorId"].notna().all()
    assert not constructors_df["constructorId"].duplicated().any()

    constructors_df = constructors_df.rename(columns={
        "constructorId": "constructor_id"
    })

    return constructors_df



def _parse_duration(value):
    # Pit stop durations can be "25.208" or "1:14.773"
    parts = str(value).strip().split(":")
    seconds = 0.0
    for part in parts:
        seconds = seconds * 60 + float(part)
    return seconds


def transform_pit_stops(pit_stops, races_df):
    if not pit_stops:
        return pd.DataFrame()

    rows = []

    # Flatten pit stops from each race
    for race in pit_stops:
        for stop in race.get("PitStops", []):
            rows.append({
                "season": race["season"],
                "round_number": race["round"],
                "race_name": race["raceName"],
                "driver_id": stop["driverId"],
                "lap": stop["lap"],
                "stop_number": stop["stop"],
                "stop_time": stop["time"],
                "duration_seconds": stop["duration"]
            })

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows)

    # Convert data types
    df["season"] = pd.to_numeric(
        df["season"], errors="raise"
    ).astype(int)

    df["round_number"] = pd.to_numeric(
        df["round_number"], errors="raise"
    ).astype(int)

    df["lap"] = pd.to_numeric(
        df["lap"], errors="raise"
    ).astype(int)

    df["stop_number"] = pd.to_numeric(
        df["stop_number"], errors="raise"
    ).astype(int)

    df["duration_seconds"] = (
        df["duration_seconds"].astype("string").str.strip()
    )

    missing_duration = (
        df["duration_seconds"].isna()
        | (df["duration_seconds"] == "")
    )

    if missing_duration.any():
        print("\n========== PIT STOPS MISSING DURATION ==========")
        print("Rows skipped:", int(missing_duration.sum()))
        df = df[~missing_duration].copy()

    if df.empty:
        return pd.DataFrame()

    df["duration_seconds"] = df["duration_seconds"].map(
        _parse_duration
    )

    df["duration_seconds"] = pd.to_numeric(
        df["duration_seconds"], errors="raise"
    )

    excessive_duration = df["duration_seconds"] > MAX_PIT_STOP_SECONDS

    if excessive_duration.any():
        print(
            "\n========== PIT STOPS EXCLUDED "
            f"(> {MAX_PIT_STOP_SECONDS}s) =========="
        )
        print("Rows skipped:", int(excessive_duration.sum()))
        df = df[~excessive_duration].copy()

    if df.empty:
        return pd.DataFrame()

    df["stop_time"] = pd.to_datetime(
        df["stop_time"],
        format="%H:%M:%S",
        errors="coerce"
    ).dt.time

    # Validate required fields
    assert df["season"].notna().all()
    assert df["round_number"].notna().all()
    assert df["driver_id"].notna().all()
    assert df["duration_seconds"].notna().all()

    assert (df["lap"] > 0).all()
    assert (df["stop_number"] > 0).all()
    assert (df["duration_seconds"] > 0).all()

    # Validate race lookup table
    assert races_df["race_id"].notna().all()

    assert not races_df.duplicated(
        subset=["season", "round_number"]
    ).any()

    # Attach race_id
    df = df.merge(
        races_df[["season", "round_number", "race_id"]],
        on=["season", "round_number"],
        how="left",
        validate="many_to_one"
    )

    assert df["race_id"].notna().all()

    # A driver cannot have two records for the same numbered stop
    assert not df.duplicated(
        subset=["race_id", "driver_id", "stop_number"]
    ).any()

    return df


def build_openf1_driver_map(drivers_df, openf1_drivers):

    # Map OpenF1 driver numbers to existing driver_id values
    code_map = {}
    name_map = {}
    number_map = {}

    for driver in drivers_df.itertuples():

        if pd.notna(driver.code):
            code_map.setdefault(
                str(driver.code).upper(), []
            ).append(driver.driver_id)

        name_map[(
            str(driver.given_name).strip().casefold(),
            str(driver.family_name).strip().casefold()
        )] = driver.driver_id

        if pd.notna(driver.permanent_number):
            number_map[int(driver.permanent_number)] = driver.driver_id

    driver_number_map = {}

    for driver in openf1_drivers:

        driver_number = driver.get("driver_number")
        acronym = str(driver.get("name_acronym") or "").upper()
        first_name = driver.get("first_name")
        last_name = driver.get("last_name")

        driver_id = None

        # Prefer the exact full name so reused codes like MAG or VER
        # resolve to the correct driver
        if first_name and last_name:
            driver_id = name_map.get((
                str(first_name).strip().casefold(),
                str(last_name).strip().casefold()
            ))

        if driver_id is None:
            driver_id = number_map.get(driver_number)

        if driver_id is None:
            code_matches = code_map.get(acronym, [])

            if len(code_matches) == 1:
                driver_id = code_matches[0]

        if driver_id is not None:
            driver_number_map[driver_number] = driver_id

    return driver_number_map


def transform_pit_stop_enrichment(
    pit_stops_df,
    drivers_df,
    openf1_drivers,
    openf1_stints,
    openf1_pit
):
    if pit_stops_df is None or pit_stops_df.empty:
        return pd.DataFrame()

    driver_number_map = build_openf1_driver_map(
        drivers_df,
        openf1_drivers
    )

    # Stationary stop times keyed by (driver_id, lap)
    stationary_map = {}

    for stop in openf1_pit:

        driver_id = driver_number_map.get(stop.get("driver_number"))
        duration = stop.get("stop_duration")

        if driver_id is None or duration is None or pd.isna(duration):
            continue

        key = (driver_id, int(stop["lap_number"]))
        stationary_map[key] = float(duration)

    # Stint intervals keyed by driver_id
    stints_by_driver = {}

    for stint in openf1_stints:

        driver_id = driver_number_map.get(stint.get("driver_number"))
        compound = stint.get("compound")

        if driver_id is None or not compound:
            continue

        compound = str(compound).upper()

        if compound == "UNKNOWN":
            continue

        stints_by_driver.setdefault(driver_id, []).append((
            int(stint["lap_start"]),
            int(stint["lap_end"]),
            compound
        ))

    rows = []

    for stop in pit_stops_df.itertuples():

        driver_id = stop.driver_id
        lap = int(stop.lap)
        stationary_seconds = stationary_map.get((driver_id, lap))
        compound = None

        # The pit stop occurs at the end of lap L, so the new tyre
        # is the compound used on lap L + 1
        for lap_start, lap_end, stint_compound in stints_by_driver.get(driver_id, []):
            if lap_start <= lap + 1 <= lap_end:
                compound = stint_compound
                break

        if stationary_seconds is None and compound is None:
            continue

        rows.append({
            "race_id": stop.race_id,
            "driver_id": driver_id,
            "stop_number": int(stop.stop_number),
            "stationary_seconds": stationary_seconds,
            "compound": compound
        })

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows)

    df["stationary_seconds"] = pd.to_numeric(
        df["stationary_seconds"], errors="coerce"
    )

    measured = df["stationary_seconds"].notna()

    if measured.any():
        assert (df.loc[measured, "stationary_seconds"] > 0).all()

    assert not df.duplicated(
        subset=["race_id", "driver_id", "stop_number"]
    ).any()

    return df


def transform_sessions(matched_sessions):

    if not matched_sessions:
        return pd.DataFrame()

    rows = []

    for race_id, session in matched_sessions:

        date_start = session.get("date_start")
        date_end = session.get("date_end")

        rows.append({
            "race_id": int(race_id),
            "session_key": int(session["session_key"]),
            "session_name": session.get("session_name") or "Race",
            "session_type": session.get("session_type"),
            "date_start": (
                pd.to_datetime(date_start, utc=True, format="mixed")
                if date_start else None
            ),
            "date_end": (
                pd.to_datetime(date_end, utc=True, format="mixed")
                if date_end else None
            ),
            "circuit_short_name": session.get("circuit_short_name"),
            "country_name": session.get("country_name"),
            "location": session.get("location"),
            "year": int(
                session.get("year")
                or pd.to_datetime(date_start).year
            )
        })

    df = pd.DataFrame(rows)

    assert df["race_id"].notna().all()
    assert df["session_key"].notna().all()
    assert not df.duplicated(subset=["race_id"]).any()
    assert not df.duplicated(subset=["session_key"]).any()

    return df


def transform_laps(
    openf1_laps,
    openf1_stints,
    openf1_positions,
    drivers_df,
    openf1_drivers,
    session_id,
    race_id
):

    if not openf1_laps:
        return pd.DataFrame()

    driver_number_map = build_openf1_driver_map(
        drivers_df,
        openf1_drivers
    )

    # Stint intervals keyed by OpenF1 driver number
    stints_by_driver = {}

    for stint in openf1_stints:

        driver_number = stint.get("driver_number")
        compound = stint.get("compound")

        if driver_number is None:
            continue

        if compound:
            compound = str(compound).upper()

            if compound == "UNKNOWN":
                compound = None
        else:
            compound = None

        stints_by_driver.setdefault(driver_number, []).append({
            "lap_start": int(stint["lap_start"]),
            "lap_end": int(stint["lap_end"]),
            "compound": compound,
            "tyre_age_at_start": stint.get("tyre_age_at_start"),
            "stint_number": stint.get("stint_number")
        })

    rows = []
    skipped = 0

    for lap in openf1_laps:

        driver_number = lap.get("driver_number")
        driver_id = driver_number_map.get(driver_number)

        if driver_id is None:
            skipped += 1
            continue

        lap_number = int(lap["lap_number"])
        lap_start = lap.get("date_start")

        compound = None
        tyre_age = None
        stint_number = None

        for stint in stints_by_driver.get(driver_number, []):

            if stint["lap_start"] <= lap_number <= stint["lap_end"]:

                compound = stint["compound"]
                stint_number = stint["stint_number"]

                if stint["tyre_age_at_start"] is not None:
                    tyre_age = int(stint["tyre_age_at_start"]) + (
                        lap_number - stint["lap_start"]
                    )
                break

        rows.append({
            "session_id": int(session_id),
            "race_id": int(race_id),
            "driver_id": driver_id,
            "driver_number": int(driver_number),
            "lap_number": lap_number,
            "lap_time_seconds": lap.get("lap_duration"),
            "sector1_seconds": lap.get("duration_sector_1"),
            "sector2_seconds": lap.get("duration_sector_2"),
            "sector3_seconds": lap.get("duration_sector_3"),
            "speed_i1_kph": lap.get("i1_speed"),
            "speed_i2_kph": lap.get("i2_speed"),
            "speed_st_kph": lap.get("st_speed"),
            "compound": compound,
            "tyre_age": tyre_age,
            "stint_number": stint_number,
            "position": None,
            "is_pit_out_lap": bool(lap.get("is_pit_out_lap") or False),
            "lap_start_time": (
                pd.to_datetime(lap_start, utc=True, format="mixed")
                if lap_start else None
            )
        })

    if skipped:
        print(
            "\n========== LAPS SKIPPED (UNKNOWN DRIVER) =========="
        )
        print("Rows skipped:", skipped)

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows)

    for column in [
        "lap_time_seconds",
        "sector1_seconds",
        "sector2_seconds",
        "sector3_seconds",
        "speed_i1_kph",
        "speed_i2_kph",
        "speed_st_kph",
        "tyre_age",
        "stint_number"
    ]:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    df["lap_start_time"] = pd.to_datetime(
        df["lap_start_time"], utc=True, format="mixed"
    )

    # Estimate lap end time from lap duration, falling back to the
    # next lap start for laps without a recorded duration
    df = df.sort_values(
        ["driver_number", "lap_number"]
    ).reset_index(drop=True)

    next_lap_start = df.groupby("driver_number")[
        "lap_start_time"
    ].shift(-1)

    lap_end_time = df["lap_start_time"] + pd.to_timedelta(
        df["lap_time_seconds"], unit="s"
    )

    df["lap_end_time"] = lap_end_time.fillna(next_lap_start)
    df["lap_end_time"] = df["lap_end_time"].fillna(
        df["lap_start_time"]
    )

    # Position at the end of each lap
    if openf1_positions:

        positions_df = pd.DataFrame(openf1_positions)
        positions_df["date"] = pd.to_datetime(
            positions_df["date"], utc=True, format="mixed"
        )
        positions_df["position"] = pd.to_numeric(
            positions_df["position"], errors="coerce"
        )
        positions_df = positions_df.sort_values("date")

        for driver_number, group in df.groupby("driver_number"):

            driver_positions = positions_df[
                (positions_df["driver_number"] == driver_number)
                & positions_df["date"].notna()
            ]

            if driver_positions.empty:
                continue

            group_sorted = group.sort_values("lap_end_time")
            group_sorted = group_sorted[
                group_sorted["lap_end_time"].notna()
            ]

            if group_sorted.empty:
                continue

            merged = pd.merge_asof(
                group_sorted,
                driver_positions[["date", "position"]].rename(
                    columns={"position": "position_at_lap"}
                ),
                left_on="lap_end_time",
                right_on="date",
                direction="backward"
            )

            df.loc[group_sorted.index, "position"] = merged[
                "position_at_lap"
            ].values

    df["position"] = pd.to_numeric(
        df["position"], errors="coerce"
    )

    assert df["lap_number"].gt(0).all()
    assert not df.duplicated(
        subset=["session_id", "driver_id", "lap_number"]
    ).any()

    timed = df["lap_time_seconds"].notna()
    if timed.any():
        assert (df.loc[timed, "lap_time_seconds"] > 0).all()

    for column in [
        "sector1_seconds",
        "sector2_seconds",
        "sector3_seconds"
    ]:
        measured = df[column].notna()
        if measured.any():
            assert (df.loc[measured, column] > 0).all()

    for column in [
        "speed_i1_kph",
        "speed_i2_kph",
        "speed_st_kph"
    ]:
        measured = df[column].notna()
        if measured.any():
            assert (df.loc[measured, column] >= 0).all()

    positioned = df["position"].notna()
    if positioned.any():
        assert (df.loc[positioned, "position"] >= 1).all()

    columns = [
        "session_id",
        "race_id",
        "driver_id",
        "driver_number",
        "lap_number",
        "lap_time_seconds",
        "sector1_seconds",
        "sector2_seconds",
        "sector3_seconds",
        "speed_i1_kph",
        "speed_i2_kph",
        "speed_st_kph",
        "compound",
        "tyre_age",
        "stint_number",
        "position",
        "is_pit_out_lap",
        "lap_start_time"
    ]

    return df[columns]
