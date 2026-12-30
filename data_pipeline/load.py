
from sqlalchemy import MetaData, Table, select, update, bindparam
from sqlalchemy.dialects.postgresql import insert
from database.connection import get_engine
import pandas as pd


def load_races(df):
 if df.empty:
   return 0
 else:
    columns = ["season",
        "round_number",
        "race_name",
        "race_date",
        "circuit_id"]
    metadata = MetaData()
    records = df[columns].to_dict(orient="records")
    races_table = Table("races", metadata, autoload_with=get_engine())
    stmt = insert(races_table)
    stmt = (stmt.on_conflict_do_update(index_elements=["season", "round_number"],
    set_={"race_name": stmt.excluded.race_name,
          "race_date": stmt.excluded.race_date,
          "circuit_id": stmt.excluded.circuit_id},
          where=(races_table.c.race_name.is_distinct_from(stmt.excluded.race_name) | races_table.c.race_date.is_distinct_from(stmt.excluded.race_date) | races_table.c.circuit_id.is_distinct_from(stmt.excluded.circuit_id))).returning(races_table.c.race_id))
    with get_engine().begin() as connection:
     result = connection.execute(stmt, records)
     processed_rows = len(result.fetchall())
    return processed_rows



def load_circuits(df):
 if df.empty:
    return 0
 else:

    records = df.to_dict(orient="records")
    metadata = MetaData()
    circuits_table = Table( "circuits", metadata, autoload_with=get_engine())
    stmt = insert(circuits_table)
    stmt = (stmt.on_conflict_do_update( index_elements=["circuit_ref"],
    set_={ "circuit_name": stmt.excluded.circuit_name,
           "locality": stmt.excluded.locality,
           "country": stmt.excluded.country,
           "latitude": stmt.excluded.latitude,
           "longitude": stmt.excluded.longitude },
     where=(circuits_table.c.circuit_name.is_distinct_from(stmt.excluded.circuit_name) | circuits_table.c.locality.is_distinct_from(stmt.excluded.locality) | circuits_table.c.country.is_distinct_from(stmt.excluded.country) | circuits_table.c.latitude.is_distinct_from(stmt.excluded.latitude) | circuits_table.c.longitude.is_distinct_from(stmt.excluded.longitude))).returning(circuits_table.c.circuit_id))
    with get_engine().begin() as connection:
        result = connection.execute(stmt, records)
        processed_rows = len(result.fetchall())

    return processed_rows
   

def get_circuits():
    metadata = MetaData()
    circuits_table = Table("circuits", metadata, autoload_with=get_engine())

    with get_engine().connect() as connection:
        result = connection.execute(
            select(
                circuits_table.c.circuit_ref,
                circuits_table.c.circuit_id
            )
        )
        circuits_df = pd.DataFrame(result.fetchall(), columns=result.keys())

    return circuits_df



def load_drivers(df):
    if df.empty:
        return 0

    metadata = MetaData()
    drivers_table = Table("drivers", metadata, autoload_with=get_engine())

    columns = [
        "driver_id",
        "permanent_number",
        "code",
        "url",
        "given_name",
        "family_name",
        "date_of_birth",
        "nationality"
    ]

    records = df[columns].to_dict(orient="records")

    stmt = insert(drivers_table)

    stmt = (
        stmt.on_conflict_do_update(
            index_elements=["driver_id"],
            set_={
                "permanent_number": stmt.excluded.permanent_number,
                "code": stmt.excluded.code,
                "url": stmt.excluded.url,
                "given_name": stmt.excluded.given_name,
                "family_name": stmt.excluded.family_name,
                "date_of_birth": stmt.excluded.date_of_birth,
                "nationality": stmt.excluded.nationality
            },
            where=(
                drivers_table.c.permanent_number.is_distinct_from(stmt.excluded.permanent_number)
                | drivers_table.c.code.is_distinct_from(stmt.excluded.code)
                | drivers_table.c.url.is_distinct_from(stmt.excluded.url)
                | drivers_table.c.given_name.is_distinct_from(stmt.excluded.given_name)
                | drivers_table.c.family_name.is_distinct_from(stmt.excluded.family_name)
                | drivers_table.c.date_of_birth.is_distinct_from(stmt.excluded.date_of_birth)
                | drivers_table.c.nationality.is_distinct_from(stmt.excluded.nationality)
            )
        )
        .returning(drivers_table.c.driver_id)
    )

    with get_engine().begin() as connection:
        result = connection.execute(stmt, records)
        processed_rows = len(result.fetchall())

    return processed_rows



def load_constructors(df):
    if df.empty:
        return 0

    metadata = MetaData()
    constructors_table = Table("constructors", metadata, autoload_with=get_engine())

    columns = [
        "constructor_id",
        "url",
        "name",
        "nationality"
    ]

    records = df[columns].to_dict(orient="records")

    stmt = insert(constructors_table)

    stmt = (
        stmt.on_conflict_do_update(
            index_elements=["constructor_id"],
            set_={
                "url": stmt.excluded.url,
                "name": stmt.excluded.name,
                "nationality": stmt.excluded.nationality
            },
            where=(
                constructors_table.c.url.is_distinct_from(stmt.excluded.url)
                | constructors_table.c.name.is_distinct_from(stmt.excluded.name)
                | constructors_table.c.nationality.is_distinct_from(stmt.excluded.nationality)
            )
        )
        .returning(constructors_table.c.constructor_id)
    )

    with get_engine().begin() as connection:
        result = connection.execute(stmt, records)
        processed_rows = len(result.fetchall())

    return processed_rows





def load_results(df):
    if df.empty:
        return 0

    metadata = MetaData()

    results_table = Table(
        "results",
        metadata,
        autoload_with=get_engine()
    )

    # Validate required foreign-key columns
    assert df["race_id"].notna().all()
    assert df["driver_id"].notna().all()
    assert df["constructor_id"].notna().all()

    columns = [
        "race_id",
        "driver_id",
        "constructor_id",
        "grid",
        "position",
        "points",
        "laps",
        "status"
    ]

    records = df[columns].to_dict(orient="records")

    # Replace the complete results dataset in one transaction
    with get_engine().begin() as connection:

        # Delete previous results
        connection.execute(
            results_table.delete()
        )

        # Insert all extracted results
        stmt = insert(results_table)

        connection.execute(stmt, records)

    return len(records)




def load_pit_stops(df):
    if df.empty:
        return 0

    metadata = MetaData()
    pit_stops_table = Table(
        "pit_stops",
        metadata,
        autoload_with=get_engine()
    )

    # Validate required foreign-key columns
    assert df["race_id"].notna().all()
    assert df["driver_id"].notna().all()
    assert df["lap"].notna().all()
    assert df["stop_number"].notna().all()
    assert df["duration_seconds"].notna().all()

    columns = [
        "race_id",
        "driver_id",
        "lap",
        "stop_number",
        "stop_time",
        "duration_seconds"
    ]

    records = df[columns].to_dict(orient="records")

    stmt = insert(pit_stops_table)

    stmt = (
        stmt.on_conflict_do_update(
            index_elements=[
                "race_id",
                "driver_id",
                "stop_number"
            ],
            set_={
                "lap": stmt.excluded.lap,
                "stop_time": stmt.excluded.stop_time,
                "duration_seconds": stmt.excluded.duration_seconds
            },
            where=(
                pit_stops_table.c.lap.is_distinct_from(stmt.excluded.lap)
                | pit_stops_table.c.stop_time.is_distinct_from(stmt.excluded.stop_time)
                | pit_stops_table.c.duration_seconds.is_distinct_from(stmt.excluded.duration_seconds)
            )
        )
        .returning(pit_stops_table.c.pit_stop_id)
    )

    with get_engine().begin() as connection:
        result = connection.execute(stmt, records)
        processed_rows = len(result.fetchall())

    return processed_rows


def update_pit_stop_enrichment(df):
    if df.empty:
        return 0

    metadata = MetaData()
    pit_stops_table = Table(
        "pit_stops",
        metadata,
        autoload_with=get_engine()
    )

    assert df["race_id"].notna().all()
    assert df["driver_id"].notna().all()
    assert df["stop_number"].notna().all()

    columns = [
        "race_id",
        "driver_id",
        "stop_number",
        "stationary_seconds",
        "compound"
    ]

    renamed = df[columns].astype(object).where(df[columns].notna(), None)

    renamed = renamed.rename(columns={
        "race_id": "b_race_id",
        "driver_id": "b_driver_id",
        "stop_number": "b_stop_number",
        "stationary_seconds": "b_stationary_seconds",
        "compound": "b_compound"
    })

    records = renamed.to_dict(orient="records")

    stmt = (
        update(pit_stops_table)
        .where(
            pit_stops_table.c.race_id == bindparam("b_race_id"),
            pit_stops_table.c.driver_id == bindparam("b_driver_id"),
            pit_stops_table.c.stop_number == bindparam("b_stop_number")
        )
        .values(
            stationary_seconds=bindparam("b_stationary_seconds"),
            compound=bindparam("b_compound")
        )
        .where(
            pit_stops_table.c.stationary_seconds.is_distinct_from(
                bindparam("b_stationary_seconds")
            )
            | pit_stops_table.c.compound.is_distinct_from(
                bindparam("b_compound")
            )
        )
    )

    with get_engine().begin() as connection:
        processed_rows = 0

        for record in records:
            result = connection.execute(stmt, record)
            processed_rows += result.rowcount or 0

    return processed_rows


def get_races():
    metadata = MetaData()
    races_table = Table("races", metadata, autoload_with=get_engine())

    with get_engine().connect() as connection:
        result = connection.execute(
            select(
                races_table.c.season,
                races_table.c.round_number,
                races_table.c.race_id
            )
        )

        races_df = pd.DataFrame(
            result.fetchall(),
            columns=result.keys()
        )

    return races_df

def load_sessions(df):
    if df.empty:
        return 0

    metadata = MetaData()
    sessions_table = Table(
        "sessions",
        metadata,
        autoload_with=get_engine()
    )

    assert df["race_id"].notna().all()
    assert df["session_key"].notna().all()

    columns = [
        "race_id",
        "session_key",
        "session_name",
        "session_type",
        "date_start",
        "date_end",
        "circuit_short_name",
        "country_name",
        "location",
        "year"
    ]

    sessions_df = df[columns].copy()

    for column in ["date_start", "date_end"]:
        sessions_df[column] = sessions_df[column].apply(
            lambda value: (
                None if pd.isna(value) else value.to_pydatetime()
            )
        )

    records = (
        sessions_df
        .astype(object)
        .where(sessions_df.notna(), None)
        .to_dict(orient="records")
    )

    stmt = insert(sessions_table)

    stmt = (
        stmt.on_conflict_do_update(
            index_elements=["session_key"],
            set_={
                "race_id": stmt.excluded.race_id,
                "session_name": stmt.excluded.session_name,
                "session_type": stmt.excluded.session_type,
                "date_start": stmt.excluded.date_start,
                "date_end": stmt.excluded.date_end,
                "circuit_short_name": stmt.excluded.circuit_short_name,
                "country_name": stmt.excluded.country_name,
                "location": stmt.excluded.location,
                "year": stmt.excluded.year
            },
            where=(
                sessions_table.c.race_id.is_distinct_from(stmt.excluded.race_id)
                | sessions_table.c.session_name.is_distinct_from(stmt.excluded.session_name)
                | sessions_table.c.session_type.is_distinct_from(stmt.excluded.session_type)
                | sessions_table.c.date_start.is_distinct_from(stmt.excluded.date_start)
                | sessions_table.c.date_end.is_distinct_from(stmt.excluded.date_end)
                | sessions_table.c.circuit_short_name.is_distinct_from(stmt.excluded.circuit_short_name)
                | sessions_table.c.country_name.is_distinct_from(stmt.excluded.country_name)
                | sessions_table.c.location.is_distinct_from(stmt.excluded.location)
                | sessions_table.c.year.is_distinct_from(stmt.excluded.year)
            )
        )
        .returning(sessions_table.c.session_id)
    )

    with get_engine().begin() as connection:
        result = connection.execute(stmt, records)
        processed_rows = len(result.fetchall())

    return processed_rows


def get_sessions():
    metadata = MetaData()
    sessions_table = Table(
        "sessions",
        metadata,
        autoload_with=get_engine()
    )

    with get_engine().connect() as connection:
        result = connection.execute(
            select(
                sessions_table.c.session_id,
                sessions_table.c.session_key,
                sessions_table.c.race_id,
                sessions_table.c.year
            )
        )

        sessions_df = pd.DataFrame(
            result.fetchall(),
            columns=result.keys()
        )

    return sessions_df


def load_laps(df):
    if df.empty:
        return 0

    metadata = MetaData()
    laps_table = Table(
        "laps",
        metadata,
        autoload_with=get_engine()
    )

    assert df["session_id"].notna().all()
    assert df["race_id"].notna().all()
    assert df["driver_id"].notna().all()
    assert df["lap_number"].notna().all()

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

    laps_df = df[columns].copy()

    laps_df["lap_start_time"] = laps_df["lap_start_time"].apply(
        lambda value: (
            None if pd.isna(value) else value.to_pydatetime()
        )
    )

    records = (
        laps_df
        .astype(object)
        .where(laps_df.notna(), None)
        .to_dict(orient="records")
    )

    stmt = insert(laps_table)

    stmt = (
        stmt.on_conflict_do_update(
            index_elements=[
                "session_id",
                "driver_id",
                "lap_number"
            ],
            set_={
                "race_id": stmt.excluded.race_id,
                "driver_number": stmt.excluded.driver_number,
                "lap_time_seconds": stmt.excluded.lap_time_seconds,
                "sector1_seconds": stmt.excluded.sector1_seconds,
                "sector2_seconds": stmt.excluded.sector2_seconds,
                "sector3_seconds": stmt.excluded.sector3_seconds,
                "speed_i1_kph": stmt.excluded.speed_i1_kph,
                "speed_i2_kph": stmt.excluded.speed_i2_kph,
                "speed_st_kph": stmt.excluded.speed_st_kph,
                "compound": stmt.excluded.compound,
                "tyre_age": stmt.excluded.tyre_age,
                "stint_number": stmt.excluded.stint_number,
                "position": stmt.excluded.position,
                "is_pit_out_lap": stmt.excluded.is_pit_out_lap,
                "lap_start_time": stmt.excluded.lap_start_time
            },
            where=(
                laps_table.c.race_id.is_distinct_from(stmt.excluded.race_id)
                | laps_table.c.driver_number.is_distinct_from(stmt.excluded.driver_number)
                | laps_table.c.lap_time_seconds.is_distinct_from(stmt.excluded.lap_time_seconds)
                | laps_table.c.sector1_seconds.is_distinct_from(stmt.excluded.sector1_seconds)
                | laps_table.c.sector2_seconds.is_distinct_from(stmt.excluded.sector2_seconds)
                | laps_table.c.sector3_seconds.is_distinct_from(stmt.excluded.sector3_seconds)
                | laps_table.c.speed_i1_kph.is_distinct_from(stmt.excluded.speed_i1_kph)
                | laps_table.c.speed_i2_kph.is_distinct_from(stmt.excluded.speed_i2_kph)
                | laps_table.c.speed_st_kph.is_distinct_from(stmt.excluded.speed_st_kph)
                | laps_table.c.compound.is_distinct_from(stmt.excluded.compound)
                | laps_table.c.tyre_age.is_distinct_from(stmt.excluded.tyre_age)
                | laps_table.c.stint_number.is_distinct_from(stmt.excluded.stint_number)
                | laps_table.c.position.is_distinct_from(stmt.excluded.position)
                | laps_table.c.is_pit_out_lap.is_distinct_from(stmt.excluded.is_pit_out_lap)
                | laps_table.c.lap_start_time.is_distinct_from(stmt.excluded.lap_start_time)
            )
        )
        .returning(laps_table.c.lap_id)
    )

    with get_engine().begin() as connection:
        result = connection.execute(stmt, records)
        processed_rows = len(result.fetchall())

    return processed_rows
