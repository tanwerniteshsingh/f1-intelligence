import pandas as pd
import plotly.express as px
import streamlit as st

from app.data_access import (
    get_constructor_pit_stop_stats,
    get_constructor_standings,
    get_constructor_telemetry_stats,
)
from app.theme import (
    ACCENT_SCALE,
    render_metric_cards,
    style_figure,
)


def show_constructor_intelligence(season):

    st.title("CONSTRUCTOR INTELLIGENCE")
    st.caption("Team performance and championship analysis")

    if season == "All Seasons":
        st.info(
            "Select an individual season to analyse constructor standings."
        )
        return

    standings = get_constructor_standings(season)

    if not standings:
        st.warning("No constructor data available for this season.")
        return

    df = pd.DataFrame(standings)
    for column in ["total_points", "wins", "podiums", "races_entered"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    constructors = ["All Constructors"] + df["constructor_name"].tolist()
    selected_constructor = st.selectbox(
        "Select Constructor",
        constructors
    )

    if selected_constructor != "All Constructors":
        display_df = df[
            df["constructor_name"] == selected_constructor
        ]
    else:
        display_df = df.copy()

    tab_championship, tab_telemetry, tab_pit = st.tabs([
        "CHAMPIONSHIP",
        "TELEMETRY",
        "PIT STOPS"
    ])

    with tab_championship:
        render_championship(
            df, display_df, selected_constructor, season
        )

    with tab_telemetry:
        render_telemetry(season, selected_constructor)

    with tab_pit:
        render_pit_stops(season, selected_constructor)


def render_championship(df, display_df, selected_constructor, season):

    if selected_constructor != "All Constructors":
        row = display_df.iloc[0]
        render_metric_cards([
            ("POINTS", f"{row['total_points']:.0f}", "Championship points"),
            ("WINS", f"{row['wins']:.0f}", "Race victories"),
            ("PODIUMS", f"{row['podiums']:.0f}", "Top 3 finishes"),
            ("RACES", f"{row['races_entered']:.0f}", "Races entered")
        ], columns=4)

    st.markdown(f"**{season} Constructor Championship Standings**")

    chart_df = df.sort_values("total_points", ascending=True)

    fig = px.bar(
        chart_df,
        x="total_points",
        y="constructor_name",
        orientation="h",
        text="total_points",
        color="total_points",
        color_continuous_scale=ACCENT_SCALE,
        labels={
            "total_points": "Points",
            "constructor_name": "Constructor"
        }
    )
    style_figure(fig, height=max(420, 34 * len(chart_df)))
    fig.update_layout(coloraxis_showscale=False)
    fig.update_xaxes(title_text="Championship Points")
    fig.update_yaxes(title_text="")
    st.plotly_chart(fig, width="stretch")

    st.markdown("**Constructor Statistics**")

    if selected_constructor != "All Constructors":
        st.dataframe(display_df, width="stretch", hide_index=True)
    else:
        st.dataframe(
            display_df.sort_values("total_points", ascending=False),
            width="stretch",
            hide_index=True
        )


def render_telemetry(season, selected_constructor):

    telemetry_stats = get_constructor_telemetry_stats(season)

    if not telemetry_stats:
        st.info(
            "No lap telemetry data available for this season. "
            "Lap telemetry is available from 2023 onwards."
        )
        return

    telemetry_df = pd.DataFrame(telemetry_stats)

    for column in [
        "total_laps",
        "timed_laps",
        "avg_lap_time_seconds",
        "fastest_lap_seconds",
        "avg_speed_trap_kph",
        "max_speed_trap_kph"
    ]:
        telemetry_df[column] = pd.to_numeric(
            telemetry_df[column], errors="coerce"
        )

    if selected_constructor != "All Constructors":
        telemetry_display = telemetry_df[
            telemetry_df["constructor_name"] == selected_constructor
        ]
    else:
        telemetry_display = telemetry_df.copy()

    st.markdown(f"**{season} Constructor Telemetry Performance**")

    if telemetry_display.empty:
        st.info(
            "No lap telemetry data available for the selected constructor."
        )
        return

    if selected_constructor != "All Constructors":
        row = telemetry_display.iloc[0]
        render_metric_cards([
            ("TIMED LAPS", f"{row['timed_laps']:,.0f}", "Valid lap times"),
            (
                "AVERAGE LAP",
                f"{row['avg_lap_time_seconds']:.3f}s",
                "Across all races"
            ),
            (
                "FASTEST LAP",
                f"{row['fastest_lap_seconds']:.3f}s",
                "Season best"
            ),
            (
                "MAX SPEED TRAP",
                f"{row['max_speed_trap_kph']:.0f} kph",
                f"Avg {row['avg_speed_trap_kph']:.1f} kph"
            )
        ], columns=4)

    chart_df = telemetry_display.sort_values(
        "avg_lap_time_seconds",
        ascending=True
    )

    fig = px.bar(
        chart_df,
        x="avg_lap_time_seconds",
        y="constructor_name",
        orientation="h",
        text="avg_lap_time_seconds",
        color="avg_lap_time_seconds",
        color_continuous_scale=ACCENT_SCALE,
        labels={
            "avg_lap_time_seconds": "Average Lap Time (s)",
            "constructor_name": "Constructor"
        }
    )
    style_figure(fig, height=max(360, 42 * len(chart_df)))
    fig.update_layout(coloraxis_showscale=False)
    fig.update_xaxes(title_text="Average Lap Time (seconds)")
    fig.update_yaxes(title_text="")
    st.plotly_chart(fig, width="stretch")

    telemetry_table = chart_df[[
        "constructor_name",
        "total_laps",
        "timed_laps",
        "avg_lap_time_seconds",
        "fastest_lap_seconds",
        "avg_speed_trap_kph",
        "max_speed_trap_kph"
    ]].rename(columns={
        "constructor_name": "Constructor",
        "total_laps": "Total Laps",
        "timed_laps": "Timed Laps",
        "avg_lap_time_seconds": "Avg Lap (s)",
        "fastest_lap_seconds": "Fastest Lap (s)",
        "avg_speed_trap_kph": "Avg Speed Trap (kph)",
        "max_speed_trap_kph": "Max Speed Trap (kph)"
    })

    st.dataframe(telemetry_table, width="stretch", hide_index=True)


def render_pit_stops(season, selected_constructor):

    pit_stats = get_constructor_pit_stop_stats(season)

    if not pit_stats:
        st.info("No pit stop data available for this season.")
        return

    pit_df = pd.DataFrame(pit_stats)

    for column in [
        "total_stops",
        "avg_stop_seconds",
        "median_stop_seconds",
        "fastest_stop_seconds",
        "avg_stationary_seconds",
        "median_stationary_seconds",
        "fastest_stationary_seconds"
    ]:
        pit_df[column] = pd.to_numeric(
            pit_df[column], errors="coerce"
        )

    if selected_constructor != "All Constructors":
        pit_display = pit_df[
            pit_df["constructor_name"] == selected_constructor
        ]
    else:
        pit_display = pit_df.copy()

    st.markdown(f"**{season} Constructor Pit Stop Performance**")

    if pit_display.empty:
        st.info(
            "No pit stop data available for the selected constructor."
        )
        return

    if selected_constructor != "All Constructors":
        row = pit_display.iloc[0]
        render_metric_cards([
            ("PIT STOPS", f"{row['total_stops']:.0f}", "Total stops"),
            (
                "MEDIAN PIT STOP",
                f"{row['median_stationary_seconds']:.3f}s",
                "Stationary time"
            ),
            (
                "FASTEST PIT STOP",
                f"{row['fastest_stationary_seconds']:.3f}s",
                "Stationary time"
            ),
            (
                "MEDIAN PIT LANE",
                f"{row['median_stop_seconds']:.3f}s",
                "Pit lane time"
            )
        ], columns=4)

    chart_df = pit_display.sort_values(
        "median_stop_seconds",
        ascending=True
    )

    fig = px.bar(
        chart_df,
        x="median_stop_seconds",
        y="constructor_name",
        orientation="h",
        text="median_stop_seconds",
        color="median_stop_seconds",
        color_continuous_scale=ACCENT_SCALE,
        labels={
            "median_stop_seconds": "Median Pit Lane Time (s)",
            "constructor_name": "Constructor"
        }
    )
    style_figure(fig, height=max(360, 42 * len(chart_df)))
    fig.update_layout(coloraxis_showscale=False)
    fig.update_xaxes(title_text="Median Pit Lane Time (seconds)")
    fig.update_yaxes(title_text="")
    st.plotly_chart(fig, width="stretch")

    display_df = pit_display.sort_values(
        "median_stop_seconds",
        ascending=True
    )[[
        "constructor_name",
        "total_stops",
        "avg_stop_seconds",
        "median_stop_seconds",
        "fastest_stop_seconds",
        "avg_stationary_seconds",
        "median_stationary_seconds",
        "fastest_stationary_seconds"
    ]].rename(columns={
        "constructor_name": "Constructor",
        "total_stops": "Stops",
        "avg_stop_seconds": "Avg Pit Lane (s)",
        "median_stop_seconds": "Median Pit Lane (s)",
        "fastest_stop_seconds": "Fastest Pit Lane (s)",
        "avg_stationary_seconds": "Avg Pit Stop (s)",
        "median_stationary_seconds": "Median Pit Stop (s)",
        "fastest_stationary_seconds": "Fastest Pit Stop (s)"
    })

    st.dataframe(display_df, width="stretch", hide_index=True)
