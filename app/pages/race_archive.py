import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from app.data_access import (
    get_race_pit_stops,
    get_race_winners,
    get_session_laps,
)
from app.theme import (
    ACCENT,
    ACCENT_LIGHT,
    ACCENT_SCALE,
    COMPOUND_COLORS,
    render_metric_cards,
    style_figure,
)
from data_pipeline.telemetry_trace import get_lap_trace


def show_race_archive(season):

    st.title("RACE ARCHIVE")
    st.caption("Explore Formula 1 races and historical winners")

    if season == "All Seasons":
        st.info("Select a season to explore its race archive.")
        return

    races = get_race_winners(season)

    if not races:
        st.warning("No race data available for this season.")
        return

    df = pd.DataFrame(races)

    race_options = {
        f"Round {row.round_number} — {row.race_name}": row.round_number
        for row in df.itertuples()
    }

    selected_race = st.selectbox(
        "Select Grand Prix",
        list(race_options.keys())
    )

    selected_round = race_options[selected_race]
    race = df[df["round_number"] == selected_round].iloc[0]

    st.subheader(race["race_name"])
    st.caption(f"Round {race['round_number']} · {race['race_date']}")

    render_metric_cards([
        ("ROUND", race["round_number"], f"Season {season}"),
        ("WINNER", race["driver_name"], race["constructor_name"]),
        ("WINNER POINTS", race["points"], "Grand Prix points"),
        ("RACE DATE", race["race_date"], "Scheduled date")
    ], columns=4)

    pit_stops = get_race_pit_stops(season, selected_round)
    laps = get_session_laps(season, selected_round)

    tab_pits, tab_laps, tab_trace, tab_calendar = st.tabs([
        "PIT STOPS",
        "LAP TELEMETRY",
        "CAR TELEMETRY",
        "RACE CALENDAR"
    ])

    with tab_pits:
        render_pit_stops(pit_stops)

    laps_df = pd.DataFrame(laps) if laps else pd.DataFrame()

    with tab_laps:
        render_lap_telemetry(laps_df, season, selected_round)

    with tab_trace:
        render_car_telemetry(laps_df, season, selected_round)

    with tab_calendar:
        render_calendar(df, season)


def render_pit_stops(pit_stops):

    if not pit_stops:
        st.info("No pit stop data available for this race.")
        return

    pit_df = pd.DataFrame(pit_stops)
    pit_df["duration_seconds"] = pd.to_numeric(
        pit_df["duration_seconds"], errors="coerce"
    )
    pit_df["stationary_seconds"] = pd.to_numeric(
        pit_df["stationary_seconds"], errors="coerce"
    )

    fastest_lane = pit_df.loc[pit_df["duration_seconds"].idxmin()]
    stationary_df = pit_df[pit_df["stationary_seconds"].notna()]

    if not stationary_df.empty:
        fastest_pit_stop = stationary_df.loc[
            stationary_df["stationary_seconds"].idxmin()
        ]
        fastest_pit_value = f"{fastest_pit_stop['stationary_seconds']:.3f}s"
        fastest_driver = fastest_pit_stop["driver_name"]
    else:
        fastest_pit_value = "N/A"
        fastest_driver = fastest_lane["driver_name"]

    render_metric_cards([
        ("TOTAL STOPS", len(pit_df), "Recorded pit stops"),
        ("FASTEST PIT STOP", fastest_pit_value, "Stationary time"),
        (
            "FASTEST PIT LANE",
            f"{fastest_lane['duration_seconds']:.3f}s",
            fastest_lane["driver_name"]
        ),
        ("FASTEST DRIVER", fastest_driver, "Quickest stop")
    ], columns=4)

    chart_df = pit_df.nsmallest(15, "duration_seconds").copy()
    chart_df["stop_label"] = (
        chart_df["driver_name"]
        + " (Stop "
        + chart_df["stop_number"].astype(str)
        + ")"
    )
    chart_df = chart_df.sort_values("duration_seconds")

    fig = px.bar(
        chart_df,
        x="duration_seconds",
        y="stop_label",
        orientation="h",
        text="duration_seconds",
        color="duration_seconds",
        color_continuous_scale=ACCENT_SCALE,
        labels={
            "duration_seconds": "Pit Lane Time (s)",
            "stop_label": "Driver"
        }
    )
    style_figure(fig, height=500)
    fig.update_layout(coloraxis_showscale=False)
    fig.update_xaxes(title_text="Pit Lane Time (seconds)")
    fig.update_yaxes(title_text="")

    st.markdown("**15 Fastest Pit Lane Times**")
    st.plotly_chart(fig, width="stretch")

    display_df = pit_df[[
        "driver_name",
        "constructor_name",
        "lap",
        "stop_number",
        "stop_time",
        "duration_seconds",
        "stationary_seconds",
        "compound"
    ]].copy()
    display_df.columns = [
        "Driver",
        "Constructor",
        "Lap",
        "Stop",
        "Time of Day",
        "Pit Lane Time (s)",
        "Pit Stop Time (s)",
        "New Tyre"
    ]
    st.dataframe(display_df, width="stretch", hide_index=True)


def prepare_laps(laps_df):

    laps_df = laps_df.copy()

    for column in [
        "lap_number",
        "lap_time_seconds",
        "sector1_seconds",
        "sector2_seconds",
        "sector3_seconds",
        "speed_i1_kph",
        "speed_i2_kph",
        "speed_st_kph",
        "tyre_age",
        "stint_number",
        "position"
    ]:
        if column in laps_df.columns:
            laps_df[column] = pd.to_numeric(
                laps_df[column], errors="coerce"
            )

    for column in ["lap_start_time", "lap_end_time"]:
        if column in laps_df.columns:
            laps_df[column] = pd.to_datetime(
                laps_df[column], errors="coerce"
            )

    return laps_df


def render_lap_telemetry(laps_df, season, selected_round):

    if laps_df.empty:
        st.info(
            "No lap telemetry data available for this race. "
            "Lap telemetry is available from 2023 onwards."
        )
        return

    laps_df = prepare_laps(laps_df)
    timed_laps = laps_df[laps_df["lap_time_seconds"].notna()].copy()

    fastest_value = "N/A"
    fastest_driver = "N/A"
    fastest_lap = None

    if not timed_laps.empty:
        fastest_lap = timed_laps.loc[
            timed_laps["lap_time_seconds"].idxmin()
        ]
        fastest_value = f"{fastest_lap['lap_time_seconds']:.3f}s"
        fastest_driver = fastest_lap["driver_name"]

    speed_laps = laps_df[laps_df["speed_st_kph"].notna()]
    top_speed_value = "N/A"
    top_speed_driver = "No speed trap data"

    if not speed_laps.empty:
        top_speed = speed_laps.loc[speed_laps["speed_st_kph"].idxmax()]
        top_speed_value = f"{top_speed['speed_st_kph']:.0f} kph"
        top_speed_driver = top_speed["driver_name"]

    render_metric_cards([
        ("TIMED LAPS", f"{len(timed_laps):,}", "Laps with valid time"),
        ("FASTEST LAP", fastest_value, fastest_driver),
        ("TOP SPEED TRAP", top_speed_value, top_speed_driver),
        (
            "DRIVERS",
            laps_df["driver_name"].nunique(),
            f"{len(laps_df):,} total laps"
        )
    ], columns=4)

    if timed_laps.empty:
        return

    st.markdown("<div class='section-spacer'></div>", unsafe_allow_html=True)
    st.markdown("**Race Pace by Lap**")

    driver_fastest = (
        timed_laps
        .sort_values("lap_time_seconds")
        .drop_duplicates(subset=["driver_name"])
        .sort_values("lap_time_seconds")
    )
    default_drivers = driver_fastest["driver_name"].head(5).tolist()
    all_drivers = sorted(laps_df["driver_name"].dropna().unique())

    control_col1, control_col2 = st.columns([3, 1])

    with control_col1:
        selected_pace_drivers = st.multiselect(
            "Drivers to compare",
            all_drivers,
            default=default_drivers,
            key=f"pace_drivers_{season}_{selected_round}"
        )

    with control_col2:
        hide_outliers = st.checkbox(
            "Hide outlier laps",
            value=True,
            key=f"pace_outliers_{season}_{selected_round}"
        )

    if not selected_pace_drivers:
        st.info("Select at least one driver to plot lap times.")
    else:
        pace_df = timed_laps[
            timed_laps["driver_name"].isin(selected_pace_drivers)
        ].sort_values("lap_number")

        if hide_outliers:
            cutoff = fastest_lap["lap_time_seconds"] * 1.15
            pace_df = pace_df[
                pace_df["lap_time_seconds"] <= cutoff
            ]

        if pace_df.empty:
            st.info("No laps remain after filtering outliers.")
        else:
            fig = px.line(
                pace_df,
                x="lap_number",
                y="lap_time_seconds",
                color="driver_name",
                markers=True,
                hover_data={
                    "compound": True,
                    "tyre_age": True,
                    "position": True,
                    "stint_number": True
                },
                labels={
                    "lap_number": "Lap",
                    "lap_time_seconds": "Lap Time (s)",
                    "driver_name": "Driver",
                    "compound": "Compound",
                    "tyre_age": "Tyre Age",
                    "position": "Position",
                    "stint_number": "Stint"
                }
            )
            style_figure(fig, height=420, showlegend=True)
            fig.update_traces(marker={"size": 4}, line={"width": 2})
            fig.update_xaxes(title_text="Lap Number")
            fig.update_yaxes(title_text="Lap Time (seconds)")
            fig.update_layout(
                legend={
                    "orientation": "h",
                    "yanchor": "bottom",
                    "y": 1.02,
                    "x": 0
                }
            )
            st.plotly_chart(fig, width="stretch")

    st.markdown("<div class='section-spacer'></div>", unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Fastest Lap by Driver**")
        fig = px.bar(
            driver_fastest,
            x="lap_time_seconds",
            y="driver_name",
            orientation="h",
            text="lap_time_seconds",
            color="lap_time_seconds",
            color_continuous_scale=ACCENT_SCALE,
            labels={
                "lap_time_seconds": "Fastest Lap (s)",
                "driver_name": "Driver"
            }
        )
        style_figure(fig, height=max(360, 26 * len(driver_fastest)))
        fig.update_layout(coloraxis_showscale=False)
        fig.update_xaxes(title_text="Fastest Lap Time (seconds)")
        fig.update_yaxes(title_text="")
        st.plotly_chart(fig, width="stretch")

    with col2:
        st.markdown("**Tyre Strategy Timeline**")
        strategy_df = laps_df[
            laps_df["lap_start_time"].notna()
            & laps_df["lap_end_time"].notna()
            & laps_df["lap_time_seconds"].notna()
            & laps_df["compound"].notna()
        ].copy()

        if strategy_df.empty:
            st.info(
                "No lap timing segments available for a tyre "
                "strategy timeline."
            )
        else:
            strategy_df["lap_end_time"] = (
                strategy_df["lap_start_time"]
                + pd.to_timedelta(
                    strategy_df["lap_time_seconds"].fillna(0),
                    unit="s"
                )
            )

            segments = (
                strategy_df
                .sort_values(["driver_name", "lap_number"])
                .groupby(
                    ["driver_name", "stint_number", "compound"],
                    dropna=False
                )
                .agg(
                    start=("lap_start_time", "min"),
                    end=("lap_end_time", "max"),
                    laps=("lap_number", "count")
                )
                .reset_index()
            )

            fig = px.timeline(
                segments,
                x_start="start",
                x_end="end",
                y="driver_name",
                color="compound",
                color_discrete_map=COMPOUND_COLORS,
                hover_data={
                    "laps": True,
                    "stint_number": True,
                    "start": False,
                    "end": False
                },
                labels={
                    "driver_name": "",
                    "compound": "Compound",
                    "laps": "Laps",
                    "stint_number": "Stint"
                }
            )
            fig.update_yaxes(autorange="reversed")
            style_figure(fig, height=max(360, 28 * len(all_drivers)), showlegend=True)
            fig.update_layout(
                legend={
                    "orientation": "h",
                    "yanchor": "bottom",
                    "y": 1.02,
                    "x": 0
                }
            )
            fig.update_xaxes(title_text="Session Time")
            st.plotly_chart(fig, width="stretch")

    st.markdown("**Fastest 15 Laps**")
    fastest_table = timed_laps.nsmallest(
        15, "lap_time_seconds"
    )[[
        "driver_name",
        "constructor_name",
        "lap_number",
        "lap_time_seconds",
        "sector1_seconds",
        "sector2_seconds",
        "sector3_seconds",
        "speed_st_kph",
        "compound",
        "tyre_age",
        "stint_number",
        "position"
    ]].rename(columns={
        "driver_name": "Driver",
        "constructor_name": "Constructor",
        "lap_number": "Lap",
        "lap_time_seconds": "Lap Time (s)",
        "sector1_seconds": "S1 (s)",
        "sector2_seconds": "S2 (s)",
        "sector3_seconds": "S3 (s)",
        "speed_st_kph": "Speed Trap (kph)",
        "compound": "Tyre",
        "tyre_age": "Tyre Age",
        "stint_number": "Stint",
        "position": "Position"
    })

    st.dataframe(fastest_table, width="stretch", hide_index=True)


def render_car_telemetry(laps_df, season, selected_round):

    if laps_df.empty:
        st.info(
            "No car telemetry trace available for this race. "
            "Car telemetry is available from 2023 onwards."
        )
        return

    laps_df = prepare_laps(laps_df)
    timed_driver_laps = laps_df[laps_df["lap_time_seconds"].notna()]

    if timed_driver_laps.empty:
        st.info("No timed laps available to load car telemetry.")
        return

    driver_options = sorted(
        timed_driver_laps["driver_name"].dropna().unique()
    )

    trace_col1, trace_col2 = st.columns(2)

    with trace_col1:
        selected_trace_driver = st.selectbox(
            "Select Driver",
            driver_options,
            key=f"telemetry_driver_{season}_{selected_round}"
        )

    driver_laps = (
        timed_driver_laps[
            timed_driver_laps["driver_name"] == selected_trace_driver
        ]
        .sort_values("lap_number")
    )

    lap_options = {
        f"Lap {int(row.lap_number)} — {row.lap_time_seconds:.3f}s":
            int(row.lap_number)
        for row in driver_laps.itertuples()
    }

    with trace_col2:
        selected_lap_label = st.selectbox(
            "Select Lap",
            list(lap_options.keys()),
            key=(
                f"telemetry_lap_{season}_"
                f"{selected_round}_{selected_trace_driver}"
            )
        )

    selected_lap_number = lap_options[selected_lap_label]
    lap_row = driver_laps[
        driver_laps["lap_number"] == selected_lap_number
    ].iloc[0]

    render_metric_cards([
        ("LAP TIME", f"{lap_row['lap_time_seconds']:.3f}s", f"Lap {selected_lap_number}"),
        (
            "SECTOR 1 / 2 / 3",
            (
                f"{lap_row['sector1_seconds']:.2f} / "
                f"{lap_row['sector2_seconds']:.2f} / "
                f"{lap_row['sector3_seconds']:.2f}"
                if pd.notna(lap_row["sector1_seconds"])
                and pd.notna(lap_row["sector2_seconds"])
                and pd.notna(lap_row["sector3_seconds"])
                else "N/A"
            ),
            "Seconds"
        ),
        (
            "SPEED TRAP",
            (
                f"{lap_row['speed_st_kph']:.0f} kph"
                if pd.notna(lap_row["speed_st_kph"])
                else "N/A"
            ),
            "Finish line"
        ),
        (
            "TYRE",
            lap_row["compound"] if pd.notna(lap_row["compound"]) else "N/A",
            (
                f"Age {int(lap_row['tyre_age'])} laps"
                if pd.notna(lap_row["tyre_age"])
                else "Tyre age N/A"
            )
        )
    ], columns=4)

    trace = pd.DataFrame()
    with st.spinner("Loading car telemetry..."):
        try:
            trace = get_lap_trace(
                lap_row["session_key"],
                lap_row["driver_number"],
                lap_row["lap_start_time"],
                lap_row["lap_end_time"]
            )
        except Exception:
            st.warning(
                "Could not load car telemetry trace for this lap."
            )

    missing_columns = {"speed", "throttle", "brake"} - set(trace.columns)

    if trace.empty or missing_columns:
        st.info("No car telemetry trace available for this lap.")
        return

    st.markdown("**Speed · Throttle · Brake**")

    trace_fig = make_subplots(
        rows=3,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.07,
        row_heights=[0.5, 0.25, 0.25],
        subplot_titles=("Speed (kph)", "Throttle (%)", "Brake")
    )

    trace_fig.add_trace(
        go.Scatter(
            x=trace["lap_time_seconds"],
            y=trace["speed"],
            mode="lines",
            name="Speed",
            line={"color": ACCENT, "width": 2}
        ),
        row=1,
        col=1
    )
    trace_fig.add_trace(
        go.Scatter(
            x=trace["lap_time_seconds"],
            y=trace["throttle"],
            mode="lines",
            name="Throttle",
            line={"color": ACCENT_LIGHT, "width": 1.8}
        ),
        row=2,
        col=1
    )
    trace_fig.add_trace(
        go.Scatter(
            x=trace["lap_time_seconds"],
            y=trace["brake"],
            mode="lines",
            name="Brake",
            line={"color": "#e8edf5", "width": 1.5}
        ),
        row=3,
        col=1
    )

    style_figure(
        trace_fig,
        height=620,
        margin={"l": 60, "r": 30, "t": 50, "b": 50}
    )
    trace_fig.update_xaxes(title_text="Lap Time (s)", row=3, col=1)
    trace_fig.update_yaxes(title_text="kph", row=1, col=1)
    trace_fig.update_yaxes(title_text="%", range=[0, 105], row=2, col=1)
    trace_fig.update_yaxes(range=[-5, 105], row=3, col=1)

    st.plotly_chart(trace_fig, width="stretch")


def render_calendar(df, season):

    st.markdown(f"**{season} Race Calendar**")

    display_df = df[[
        "round_number",
        "race_name",
        "race_date",
        "driver_name",
        "constructor_name",
        "points"
    ]].copy()

    display_df.columns = [
        "Round",
        "Grand Prix",
        "Date",
        "Winner",
        "Constructor",
        "Winner Points"
    ]

    st.dataframe(display_df, width="stretch", hide_index=True)
