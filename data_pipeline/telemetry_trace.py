from pathlib import Path

import pandas as pd

from data_pipeline.pit_stop_enrichment import (
    OPENF1_BASE_URL,
    make_openf1_request
)


TELEMETRY_TRACE_DIR = Path("data") / "telemetry"


def extract_car_data(session_key, driver_number):

    cache_path = (
        TELEMETRY_TRACE_DIR
        / str(session_key)
        / f"car_data_{driver_number}.parquet"
    )

    if cache_path.exists():
        return pd.read_parquet(cache_path)

    car_data = make_openf1_request(
        f"{OPENF1_BASE_URL}/car_data",
        params={
            "session_key": session_key,
            "driver_number": driver_number
        },
        timeout=60
    )

    if not car_data:
        return pd.DataFrame()

    df = pd.DataFrame(car_data)

    df["date"] = pd.to_datetime(df["date"], utc=True, format="mixed")

    for column in [
        "speed",
        "throttle",
        "brake",
        "n_gear",
        "rpm",
        "drs"
    ]:
        if column in df.columns:
            df[column] = pd.to_numeric(
                df[column], errors="coerce"
            )

    df = df.sort_values("date").reset_index(drop=True)

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(cache_path, index=False)

    return df


def get_lap_trace(
    session_key,
    driver_number,
    lap_start_time,
    lap_end_time
):

    if (
        session_key is None
        or driver_number is None
        or lap_start_time is None
        or lap_end_time is None
    ):
        return pd.DataFrame()

    car_data = extract_car_data(
        int(session_key),
        int(driver_number)
    )

    if car_data.empty:
        return car_data

    lap_start = pd.to_datetime(lap_start_time, utc=True, format="mixed")
    lap_end = pd.to_datetime(lap_end_time, utc=True, format="mixed")

    trace = car_data[
        (car_data["date"] >= lap_start)
        & (car_data["date"] <= lap_end)
    ].copy()

    if trace.empty:
        return trace

    trace["lap_time_seconds"] = (
        trace["date"] - lap_start
    ).dt.total_seconds()

    return trace.reset_index(drop=True)
