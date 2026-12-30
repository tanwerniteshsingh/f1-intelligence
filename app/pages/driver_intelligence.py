import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.data_access import (
    get_driver_pit_stop_stats,
    get_driver_standings,
    get_driver_telemetry_stats,
)
from app.theme import (
    ACCENT,
    ACCENT_SCALE,
    render_metric_cards,
    style_figure,
)


def show_driver_intelligence(season):

    st.title("DRIVER INTELLIGENCE")
    st.caption("Driver performance and championship analysis")

    if season == "All Seasons":
        st.info("Select an individual season to analyse driver standings.")
        return

    standings = get_driver_standings(season)

    if not standings:
        st.warning("No driver data available for this season.")
        return

    df = pd.DataFrame(standings)
    for column in ["total_points", "wins", "podiums", "races_entered"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    drivers = ["All Drivers"] + df["driver"].tolist()

    selected_driver = st.selectbox("Select Driver", drivers)

    if selected_driver != "All Drivers":
        display_df = df[df["driver"] == selected_driver]
    else:
        display_df = df.copy()

    tab_championship, tab_telemetry, tab_pit = st.tabs([
        "CHAMPIONSHIP",
        "TELEMETRY",
        "PIT STOPS"
    ])

    with tab_championship:
        render_championship(df, display_df, selected_driver, season)

    with tab_telemetry:
        render_telemetry(season, selected_driver)

    with tab_pit:
        render_pit_stops(season, selected_driver)


def render_championship(df, display_df, selected_driver, season):

    if selected_driver != "All Drivers":
        row = display_df.iloc[0]
        render_metric_cards([
            ("POINTS", f"{row['total_points']:.0f}", "Championship points"),
            ("WINS", f"{row['wins']:.0f}", "Race victories"),
            ("PODIUMS", f"{row['podiums']:.0f}", "Top 3 finishes"),
            ("RACES", f"{row['races_entered']:.0f}", "Races entered")
        ], columns=4)

    st.markdown(f"**{season} Driver Championship Standings**")

    chart_df = df.sort_values("total_points", ascending=True)

    fig = px.bar(
        chart_df,
        x="total_points",
        y="driver",
        orientation="h",
        text="total_points",
        color="total_points",
        color_continuous_scale=ACCENT_SCALE,
        labels={
            "total_points": "Points",
            "driver": "Driver"
        }
    )
    style_figure(fig, height=max(450, 28 * len(chart_df)))
    fig.update_layout(coloraxis_showscale=False)
    fig.update_xaxes(title_text="Championship Points")
    fig.update_yaxes(title_text="")
    st.plotly_chart(fig, width="stretch")

    st.markdown("**Driver Statistics**")

    if selected_driver != "All Drivers":
        st.dataframe(display_df, width="stretch", hide_index=True)
    else:
        st.dataframe(
            display_df.sort_values("total_points", ascending=False),
            width="stretch",
            hide_index=True
        )


def render_telemetry(season, selected_driver):

    telemetry_stats = get_driver_telemetry_stats(season)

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
        "max_speed_trap_kph",
        "avg_sector1_seconds",
        "avg_sector2_seconds",
        "avg_sector3_seconds"
    ]:
        telemetry_df[column] = pd.to_numeric(
            telemetry_df[column], errors="coerce"
        )

    if selected_driver != "All Drivers":
        telemetry_display = telemetry_df[
            telemetry_df["driver"] == selected_driver
        ]
    else:
        telemetry_display = telemetry_df.copy()

    st.markdown(f"**{season} Driver Telemetry Performance**")

    if telemetry_display.empty:
        st.info(
            "No lap telemetry data available for the selected driver."
        )
        return

    if selected_driver != "All Drivers":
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

        render_sector_radar(telemetry_df, row)

    chart_df = telemetry_display.sort_values(
        "avg_lap_time_seconds",
        ascending=True
    )

    fig = px.bar(
        chart_df,
        x="avg_lap_time_seconds",
        y="driver",
        orientation="h",
        text="avg_lap_time_seconds",
        color="avg_lap_time_seconds",
        color_continuous_scale=ACCENT_SCALE,
        labels={
            "avg_lap_time_seconds": "Average Lap Time (s)",
            "driver": "Driver"
        }
    )
    style_figure(fig, height=max(360, 30 * len(chart_df)))
    fig.update_layout(coloraxis_showscale=False)
    fig.update_xaxes(title_text="Average Lap Time (seconds)")
    fig.update_yaxes(title_text="")
    st.plotly_chart(fig, width="stretch")

    telemetry_table = chart_df[[
        "driver",
        "total_laps",
        "timed_laps",
        "avg_lap_time_seconds",
        "fastest_lap_seconds",
        "avg_speed_trap_kph",
        "max_speed_trap_kph",
        "avg_sector1_seconds",
        "avg_sector2_seconds",
        "avg_sector3_seconds"
    ]].rename(columns={
        "driver": "Driver",
        "total_laps": "Total Laps",
        "timed_laps": "Timed Laps",
        "avg_lap_time_seconds": "Avg Lap (s)",
        "fastest_lap_seconds": "Fastest Lap (s)",
        "avg_speed_trap_kph": "Avg Speed Trap (kph)",
        "max_speed_trap_kph": "Max Speed Trap (kph)",
        "avg_sector1_seconds": "Avg S1 (s)",
        "avg_sector2_seconds": "Avg S2 (s)",
        "avg_sector3_seconds": "Avg S3 (s)"
    })

    st.dataframe(telemetry_table, width="stretch", hide_index=True)


def render_sector_radar(telemetry_df, driver_row):

    sector_columns = [
        "avg_sector1_seconds",
        "avg_sector2_seconds",
        "avg_sector3_seconds"
    ]
    field_avg = telemetry_df[sector_columns].mean()
    categories = ["Sector 1", "Sector 2", "Sector 3"]

    driver_values = [
        float(driver_row[column]) / float(field_avg[column]) * 100
        for column in sector_columns
    ]
    field_values = [
        float(field_avg[column]) / float(field_avg[column]) * 100
        for column in sector_columns
    ]

    st.markdown("**Sector Profile vs Season Average**")

    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=field_values + field_values[:1],
        theta=categories + categories[:1],
        fill="toself",
        name="Season Average",
        line={"color": "#8795a8", "width": 2},
        fillcolor="rgba(135,149,168,0.12)"
    ))
    fig.add_trace(go.Scatterpolar(
        r=driver_values + driver_values[:1],
        theta=categories + categories[:1],
        fill="toself",
        name=driver_row["driver"],
        line={"color": ACCENT, "width": 3},
        fillcolor="rgba(237,24,52,0.20)"
    ))

    style_figure(fig, height=420, showlegend=True)
    fig.update_layout(
        polar={
            "bgcolor": "#080b10",
            "radialaxis": {
                "visible": True,
                "gridcolor": "#1d2633",
                "tickfont": {"color": "#8795a8"}
            },
            "angularaxis": {
                "gridcolor": "#1d2633",
                "tickfont": {
                    "family": "Rajdhani, sans-serif",
                    "color": "#e8edf5"
                }
            }
        },
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": -0.15,
            "x": 0
        }
    )
    st.plotly_chart(fig, width="stretch")


def render_pit_stops(season, selected_driver):

    pit_stats = get_driver_pit_stop_stats(season)

    if not pit_stats:
        st.info("No pit stop data available for this season.")
        return

    pit_df = pd.DataFrame(pit_stats)

    for column in [
        "total_stops",
        "avg_stop_seconds",
        "median_stop_seconds",
        "fastest_stop_seconds",
        "slowest_stop_seconds",
        "avg_stationary_seconds",
        "median_stationary_seconds",
        "fastest_stationary_seconds"
    ]:
        pit_df[column] = pd.to_numeric(
            pit_df[column], errors="coerce"
        )

    if selected_driver != "All Drivers":
        pit_display = pit_df[pit_df["driver"] == selected_driver]
    else:
        pit_display = pit_df.copy()

    st.markdown(f"**{season} Driver Pit Stop Performance**")

    if pit_display.empty:
        st.info(
            "No pit stop data available for the selected driver."
        )
        return

    if selected_driver != "All Drivers":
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
        y="driver",
        orientation="h",
        text="median_stop_seconds",
        color="median_stop_seconds",
        color_continuous_scale=ACCENT_SCALE,
        labels={
            "median_stop_seconds": "Median Pit Lane Time (s)",
            "driver": "Driver"
        }
    )
    style_figure(fig, height=max(360, 30 * len(chart_df)))
    fig.update_layout(coloraxis_showscale=False)
    fig.update_xaxes(title_text="Median Pit Lane Time (seconds)")
    fig.update_yaxes(title_text="")
    st.plotly_chart(fig, width="stretch")

    display_df = pit_display.sort_values(
        "median_stop_seconds",
        ascending=True
    )[[
        "driver",
        "total_stops",
        "avg_stop_seconds",
        "median_stop_seconds",
        "fastest_stop_seconds",
        "slowest_stop_seconds",
        "avg_stationary_seconds",
        "median_stationary_seconds",
        "fastest_stationary_seconds"
    ]].rename(columns={
        "driver": "Driver",
        "total_stops": "Stops",
        "avg_stop_seconds": "Avg Pit Lane (s)",
        "median_stop_seconds": "Median Pit Lane (s)",
        "fastest_stop_seconds": "Fastest Pit Lane (s)",
        "slowest_stop_seconds": "Slowest Pit Lane (s)",
        "avg_stationary_seconds": "Avg Pit Stop (s)",
        "median_stationary_seconds": "Median Pit Stop (s)",
        "fastest_stationary_seconds": "Fastest Pit Stop (s)"
    })

    st.dataframe(display_df, width="stretch", hide_index=True)
