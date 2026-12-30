
import pandas as pd

from data_pipeline.extract import (
    extract_races,
    extract_results,
    extract_seasons,
    extract_pit_stops
)

from data_pipeline.transform import (
    transform_races,
    transform_circuits,
    transform_drivers,
    transform_constructors,
    transform_results,
    transform_pit_stops
)

from data_pipeline.load import (
    load_circuits,
    load_races,
    get_circuits,
    load_drivers,
    load_constructors,
    load_results,
    load_pit_stops,
    get_races
)

from data_pipeline.pit_stop_enrichment import (
    OPENF1_FIRST_SEASON,
    run_pit_stop_enrichment
)

from data_pipeline.telemetry import run_telemetry_pipeline


PIT_STOP_FIRST_SEASON = 2011


def run_pipeline(years):

    if not years:
        raise ValueError("At least one season must be provided.")

    years = sorted(set(years))

    print("\n========== F1 ETL PIPELINE ==========")
    print(f"Seasons to process: {len(years)}")
    print(f"First season: {years[0]}")
    print(f"Latest season: {years[-1]}")

    all_races = []
    all_results = []
    all_pit_stops = []

    # 1. EXTRACT
    print("\n========== 1. EXTRACTION ==========")

    for index, year in enumerate(years, start=1):

        print(f"\n[{index}/{len(years)}] Extracting season {year}...")

        races = extract_races(year)
        results = extract_results(year)

        all_races.extend(races)
        all_results.extend(results)

        print(f"Races extracted: {len(races)}")
        print(f"Race result collections extracted: {len(results)}")

        # Pit stop data is only available from 2011 onwards
        if year >= PIT_STOP_FIRST_SEASON:
            pit_stops = extract_pit_stops(year)
            all_pit_stops.extend(pit_stops)
            print(f"Pit stop collections extracted: {len(pit_stops)}")
        else:
            print(f"Pit stops skipped: not available before {PIT_STOP_FIRST_SEASON}.")

    total_results = sum(
        len(race.get("Results", []))
        for race in all_results
    )

    total_pit_stops = sum(
        len(race.get("PitStops", []))
        for race in all_pit_stops
    )

    print("\nExtraction completed.")
    print("Total races extracted:", len(all_races))
    print("Total result records extracted:", total_results)
    print("Total pit stop records extracted:", total_pit_stops)

    # 2. CIRCUITS
    print("\n========== 2. CIRCUITS ==========")

    circuits_df = transform_circuits(all_races)

    circuits_loaded = load_circuits(circuits_df)

    print("Circuits transformed:", len(circuits_df))
    print("Circuits inserted/updated:", circuits_loaded)

    # 3. RACES
    print("\n========== 3. RACES ==========")

    circuits_db_df = get_circuits()

    race_dfs = []

    for year in years:

        season_races = [
            race for race in all_races
            if int(race["season"]) == year
        ]

        if not season_races:
            print(f"No races found for {year}.")
            continue

        season_df = transform_races(
            season_races,
            year,
            circuits_db_df
        )

        race_dfs.append(season_df)

        print(f"Season {year}: {len(season_df)} races transformed.")

    if race_dfs:
        races_df = pd.concat(race_dfs, ignore_index=True)
    else:
        races_df = pd.DataFrame()

    races_loaded = load_races(races_df)

    print("Total races transformed:", len(races_df))
    print("Races inserted/updated:", races_loaded)

    # 4. DRIVERS
    print("\n========== 4. DRIVERS ==========")

    drivers_df = transform_drivers(all_results)

    drivers_loaded = load_drivers(drivers_df)

    print("Drivers transformed:", len(drivers_df))
    print("Drivers inserted/updated:", drivers_loaded)

    # 5. CONSTRUCTORS
    print("\n========== 5. CONSTRUCTORS ==========")

    constructors_df = transform_constructors(all_results)

    constructors_loaded = load_constructors(constructors_df)

    print("Constructors transformed:", len(constructors_df))
    print("Constructors inserted/updated:", constructors_loaded)

    
    # 6. RESULTS
    print("\n========== 6. RESULTS ==========")

    races_db_df = get_races()

    results_df = transform_results(
        all_results,
        races_db_df
    )

    # Validate results before refreshing the database
    if results_df.empty:
        raise RuntimeError(
            "No results were transformed. "
            "Existing database results will not be deleted."
        )

    assert results_df["race_id"].notna().all()
    assert results_df["driver_id"].notna().all()
    assert results_df["constructor_id"].notna().all()

    # Check that transformation preserved every extracted result
    assert len(results_df) == total_results, (
        f"Result count mismatch: extracted {total_results}, "
        f"transformed {len(results_df)}"
    )

    print("Results extracted:", total_results)
    print("Results transformed:", len(results_df))

    # Load complete results snapshot
    results_loaded = load_results(results_df)

    print("Results loaded:", results_loaded)

    # 7. PIT STOPS
    print("\n========== 7. PIT STOPS ==========")

    pit_stops_df = pd.DataFrame()
    pit_stops_loaded = 0

    if all_pit_stops:
        pit_stops_df = transform_pit_stops(
            all_pit_stops,
            races_db_df
        )

        if not pit_stops_df.empty:
            # Transformation can only drop stops without a duration
            assert len(pit_stops_df) <= total_pit_stops, (
                f"Pit stop count mismatch: extracted {total_pit_stops}, "
                f"transformed {len(pit_stops_df)}"
            )

        pit_stops_loaded = load_pit_stops(pit_stops_df)

        print("Pit stops extracted:", total_pit_stops)
        print(
            "Pit stops skipped:",
            total_pit_stops - len(pit_stops_df)
        )
        print("Pit stops transformed:", len(pit_stops_df))
        print("Pit stops inserted/updated:", pit_stops_loaded)
    else:
        print("No pit stop data extracted.")

    # 8. PIT STOP ENRICHMENT (OpenF1)
    enrichment_years = [
        year for year in years
        if year >= OPENF1_FIRST_SEASON
    ]
    enrichment_loaded = 0

    if enrichment_years:
        enrichment_loaded = run_pit_stop_enrichment(
            enrichment_years
        )
    else:
        print("\n========== 8. PIT STOP ENRICHMENT ==========")
        print("No pit stop enrichment seasons selected.")

    # 9. TELEMETRY (OpenF1)
    telemetry_years = [
        year for year in years
        if year >= OPENF1_FIRST_SEASON
    ]
    telemetry_laps = 0

    if telemetry_years:
        telemetry_laps = run_telemetry_pipeline(
            telemetry_years
        )
    else:
        print("\n========== 9. TELEMETRY ==========")
        print("No telemetry seasons selected.")


    # 10. SUMMARY
    print("\n========== PIPELINE SUMMARY ==========")

    print("Seasons processed:", len(years))
    print(f"Season range: {years[0]} - {years[-1]}")

    print("\nExtracted and transformed records:")
    print("Circuits:", len(circuits_df))
    print("Races:", len(races_df))
    print("Drivers:", len(drivers_df))
    print("Constructors:", len(constructors_df))
    print("Results:", len(results_df))
    print("Pit stops:", len(pit_stops_df))

    print("\nInserted/updated records:")
    print("Circuits:", circuits_loaded)
    print("Races:", races_loaded)
    print("Drivers:", drivers_loaded)
    print("Constructors:", constructors_loaded)
    print("Results:", results_loaded)
    print("Pit stops:", pit_stops_loaded)
    print("Pit stop enrichment updates:", enrichment_loaded)
    print("Telemetry laps:", telemetry_laps)

    print("\nETL PIPELINE COMPLETED SUCCESSFULLY!")


def main():

    print("\nRetrieving available Formula 1 seasons...")

    years = extract_seasons()

    if not years:
        raise RuntimeError("No F1 seasons were retrieved.")

    years = sorted(set(years))

    print(f"\nAvailable seasons: {len(years)}")
    print(f"First season: {years[0]}")
    print(f"Latest season: {years[-1]}")

    run_pipeline(years)


if __name__ == "__main__":
    main()
