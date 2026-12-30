import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.data_access import (
    get_compound_usage,
    get_constructor_pit_stop_overall,
    get_dashboard_summary,
    get_driver_telemetry_overall,
    get_driver_telemetry_stats,
    get_fastest_lap,
    get_fastest_pit_stops,
    get_pace_by_round,
    get_pace_by_season,
    get_points_progression,
    get_race_pace_matrix,
    get_sector_balance,
    get_season_champions,
)
from app.theme import (
    ACCENT,
    ACCENT_LIGHT,
    ACCENT_SCALE,
    COMPOUND_COLORS,
    render_metric_cards,
    style_figure,
)


def as_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def show_dashboard(season):

    season_value = None if season == "All Seasons" else season

    st.title("ADVANCED DASHBOARD")
    st.caption(
        "Telemetry intelligence, pace trends and strategy analytics "
        "across Formula 1."
    )

    summary = get_dashboard_summary(season_value)
    fastest_lap = get_fastest_lap(season_value)

    total_laps = summary["total_laps"] or 0
    timed_laps = summary["timed_laps"] or 0
    top_speed = as_float(summary["top_speed_trap_kph"])
    avg_lap = as_float(summary["avg_lap_time_seconds"])
    avg_stationary = as_float(summary["avg_stationary_seconds"])
    total_stops = summary["total_stops"] or 0
    timed_stops = summary["timed_stops"] or 0

    if fastest_lap:
        fastest_value = f"{float(fastest_lap['lap_time_seconds']):.3f}s"
        fastest_subtitle = (
            f"{fastest_lap['driver_name']} · "
            f"{fastest_lap['race_name']}"
        )
    else:
        fastest_value = "N/A"
        fastest_subtitle = "Telemetry from 2023 onwards"

    render_metric_cards([
        (
            "LAPS ANALYSED",
            f"{total_laps:,}",
            f"{timed_laps:,} timed laps"
        ),
        (
            "FASTEST LAP",
            fastest_value,
            fastest_subtitle
        ),
        (
            "TOP SPEED TRAP",
            f"{top_speed:.0f} kph" if top_speed else "N/A",
            f"Avg {avg_lap:.3f}s lap" if avg_lap else "No telemetry"
        ),
        (
            "PIT STOPS",
            f"{total_stops:,}",
            f"{timed_stops:,} with stationary time"
        ),
        (
            "AVG PIT STOP",
            f"{avg_stationary:.3f}s" if avg_stationary else "N/A",
            "Stationary time"
        ),
        (
            "AVG SPEED TRAP",
            (
                f"{as_float(summary['avg_speed_trap_kph']):.1f} kph"
                if summary["avg_speed_trap_kph"] else "N/A"
            ),
            "Across timed laps"
        )
    ], columns=6)

    tab_overview, tab_telemetry, tab_pit = st.tabs([
        "RACE OVERVIEW",
        "TELEMETRY LAB",
        "PIT ANALYTICS"
    ])

    with tab_overview:
        render_overview_tab(season_value, season)

    with tab_telemetry:
        render_telemetry_tab(season_value)

    with tab_pit:
        render_pit_tab(season_value)


def render_overview_tab(season_value, season):

    if season_value is None:
        pace_rows = get_pace_by_season()
    else:
        pace_rows = get_pace_by_round(season_value)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**PACE TREND**")
        if not pace_rows:
            st.info(
                "No lap telemetry available for this selection. "
                "Lap telemetry is available from 2023 onwards."
            )
        else:
            pace_df = pd.DataFrame(pace_rows)
            for column in [
                "fastest_lap_seconds",
                "avg_lap_seconds",
                "top_speed_trap_kph",
                "avg_speed_trap_kph"
            ]:
                if column in pace_df.columns:
                    pace_df[column] = pd.to_numeric(
                        pace_df[column], errors="coerce"
                    )

            x_column = (
                "season" if season_value is None else "round_number"
            )
            hover_data = (
                None
                if season_value is None
                else {"race_name": True}
            )

            chart_df = pace_df.rename(columns={
                "fastest_lap_seconds": "Fastest Lap",
                "avg_lap_seconds": "Average Lap"
            })

            fig = px.line(
                chart_df,
                x=x_column,
                y=["Fastest Lap", "Average Lap"],
                markers=True,
                color_discrete_sequence=[ACCENT, ACCENT_LIGHT],
                hover_data=hover_data,
                labels={x_column: "Season" if season_value is None else "Round"}
            )

            style_figure(fig, height=340, showlegend=True)
            fig.update_yaxes(title_text="Lap Time (s)")
            st.plotly_chart(fig, width="stretch")

    with col2:
        st.markdown("**SPEED TRAP TREND**")
        if not pace_rows:
            st.info(
                "No speed trap telemetry available for this selection."
            )
        else:
            speed_df = pd.DataFrame(pace_rows)
            for column in [
                "top_speed_trap_kph",
                "avg_speed_trap_kph"
            ]:
                speed_df[column] = pd.to_numeric(
                    speed_df[column], errors="coerce"
                )

            x_column = (
                "season" if season_value is None else "round_number"
            )
            hover_data = (
                None
                if season_value is None
                else {"race_name": True}
            )

            speed_df = speed_df.rename(columns={
                "top_speed_trap_kph": "Top Speed Trap",
                "avg_speed_trap_kph": "Average Speed Trap"
            })

            fig = px.line(
                speed_df,
                x=x_column,
                y=["Top Speed Trap", "Average Speed Trap"],
                markers=True,
                color_discrete_sequence=[ACCENT, ACCENT_LIGHT],
                hover_data=hover_data,
                labels={x_column: "Season" if season_value is None else "Round"}
            )

            style_figure(fig, height=340, showlegend=True)
            fig.update_yaxes(title_text="Speed (kph)")
            st.plotly_chart(fig, width="stretch")

    st.markdown("<div class='section-spacer'></div>", unsafe_allow_html=True)

    col1, col2 = st.columns([1.6, 1])

    with col1:
        st.markdown("**CHAMPIONSHIP PROGRESSION**")
        render_championship_section(season_value)

    with col2:
        st.markdown("**TYRE COMPOUND USAGE**")
        render_compound_section(season_value)


def render_championship_section(season_value):

    if season_value is None:
        champions = get_season_champions()
        if not champions:
            st.info("No championship data available.")
            return

        champion_df = pd.DataFrame(champions)
        champion_df["total_points"] = pd.to_numeric(
            champion_df["total_points"], errors="coerce"
        )

        fig = px.bar(
            champion_df,
            x="season",
            y="total_points",
            color="driver",
            text="total_points",
            hover_data={
                "season": True,
                "driver": True,
                "wins": True,
                "total_points": True
            },
            labels={
                "season": "Season",
                "total_points": "Champion Points",
                "driver": "Champion"
            }
        )

        style_figure(fig, height=360, showlegend=True)
        fig.update_xaxes(type="category")
        fig.update_yaxes(title_text="Points")
        st.plotly_chart(fig, width="stretch")
        return

    rows = get_points_progression(season_value)
    if not rows:
        st.info("No points progression data available for this season.")
        return

    progression = pd.DataFrame(rows)
    progression["points"] = pd.to_numeric(
        progression["points"], errors="coerce"
    ).fillna(0)

    pivot = progression.pivot_table(
        index="round_number",
        columns="driver",
        values="points",
        aggfunc="sum"
    ).fillna(0).sort_index()

    top_drivers = pivot.sum().sort_values(ascending=False).head(6).index
    cumulative = pivot[list(top_drivers)].cumsum()

    palette = [
        ACCENT, ACCENT_LIGHT, "#e8edf5",
        "#2f7de1", "#3cb371", "#b05cff"
    ]

    fig = go.Figure()
    for index, driver in enumerate(top_drivers):
        fig.add_trace(go.Scatter(
            x=cumulative.index,
            y=cumulative[driver],
            mode="lines+markers",
            name=driver,
            line={
                "color": palette[index % len(palette)],
                "width": 2.5
            },
            marker={"size": 5}
        ))

    style_figure(fig, height=360, showlegend=True)
    fig.update_layout(hovermode="x unified")
    fig.update_xaxes(title_text="Round")
    fig.update_yaxes(title_text="Cumulative Points")
    st.plotly_chart(fig, width="stretch")


def render_compound_section(season_value):

    rows = get_compound_usage(season_value)
    if not rows:
        st.info(
            "No tyre compound data available. "
            "Lap telemetry is available from 2023 onwards."
        )
        return

    usage = pd.DataFrame(rows)
    usage["lap_count"] = pd.to_numeric(
        usage["lap_count"], errors="coerce"
    )

    if season_value is None:
        fig = px.bar(
            usage,
            x="season",
            y="lap_count",
            color="compound",
            color_discrete_map=COMPOUND_COLORS,
            labels={
                "season": "Season",
                "lap_count": "Laps",
                "compound": "Compound"
            }
        )
        style_figure(fig, height=360, showlegend=True)
        fig.update_xaxes(type="category")
        fig.update_yaxes(title_text="Laps")
    else:
        fig = px.pie(
            usage,
            names="compound",
            values="lap_count",
            hole=0.58,
            color="compound",
            color_discrete_map=COMPOUND_COLORS,
            labels={"compound": "Compound", "lap_count": "Laps"}
        )
        style_figure(fig, height=360, showlegend=True)
        fig.update_layout(
            margin={"l": 10, "r": 10, "t": 30, "b": 10}
        )
        fig.update_traces(
            textinfo="percent",
            textfont={"family": "Rajdhani, sans-serif", "size": 12}
        )

    st.plotly_chart(fig, width="stretch")


def render_telemetry_tab(season_value):

    if season_value is None:
        telemetry_rows = get_driver_telemetry_overall()
    else:
        telemetry_rows = get_driver_telemetry_stats(season_value)

    if not telemetry_rows:
        st.info(
            "No lap telemetry available for this selection. "
            "Lap telemetry is available from 2023 onwards."
        )
        return

    telemetry_df = pd.DataFrame(telemetry_rows)

    numeric_columns = [
        "total_laps",
        "timed_laps",
        "avg_lap_time_seconds",
        "fastest_lap_seconds",
        "avg_speed_trap_kph",
        "max_speed_trap_kph"
    ]
    for column in numeric_columns:
        if column in telemetry_df.columns:
            telemetry_df[column] = pd.to_numeric(
                telemetry_df[column], errors="coerce"
            )

    st.markdown("**DRIVER PACE VS TOP SPEED**")
    scatter_df = telemetry_df[
        telemetry_df["timed_laps"].fillna(0) >= 20
    ].dropna(subset=[
        "avg_lap_time_seconds",
        "max_speed_trap_kph"
    ])

    if scatter_df.empty:
        scatter_df = telemetry_df.dropna(subset=[
            "avg_lap_time_seconds",
            "max_speed_trap_kph"
        ])

    if scatter_df.empty:
        st.info("Not enough telemetry to compare driver pace and speed.")
    else:
        fig = px.scatter(
            scatter_df,
            x="avg_lap_time_seconds",
            y="max_speed_trap_kph",
            size="timed_laps",
            color="avg_speed_trap_kph",
            hover_name="driver",
            hover_data={
                "fastest_lap_seconds": True,
                "avg_lap_time_seconds": True,
                "max_speed_trap_kph": True,
                "timed_laps": True
            },
            color_continuous_scale=[
                "#641020", ACCENT, ACCENT_LIGHT
            ],
            size_max=42,
            labels={
                "avg_lap_time_seconds": "Average Lap Time (s)",
                "max_speed_trap_kph": "Max Speed Trap (kph)",
                "avg_speed_trap_kph": "Avg Speed Trap",
                "timed_laps": "Timed Laps",
                "fastest_lap_seconds": "Fastest Lap (s)"
            }
        )
        style_figure(fig, height=440)
        fig.update_layout(coloraxis_colorbar={
            "title": "Avg kph",
            "thickness": 12,
            "len": 0.7
        })
        fig.update_xaxes(title_text="Average Lap Time (s)")
        fig.update_yaxes(title_text="Max Speed Trap (kph)")
        st.plotly_chart(fig, width="stretch")

    st.markdown("<div class='section-spacer'></div>", unsafe_allow_html=True)

    if season_value is not None:
        st.markdown("**RELATIVE PACE HEATMAP**")
        render_relative_pace_heatmap(season_value)
        st.markdown("<div class='section-spacer'></div>", unsafe_allow_html=True)

    st.markdown("**SECTOR BALANCE — TOP 10 DRIVERS**")
    sector_rows = get_sector_balance(season_value, limit=10)

    if not sector_rows:
        st.info("No sector time data available for this selection.")
        return

    sector_df = pd.DataFrame(sector_rows)
    for column in [
        "avg_sector1_seconds",
        "avg_sector2_seconds",
        "avg_sector3_seconds"
    ]:
        sector_df[column] = pd.to_numeric(
            sector_df[column], errors="coerce"
        )

    melted = sector_df.melt(
        id_vars=["driver"],
        value_vars=[
            "avg_sector1_seconds",
            "avg_sector2_seconds",
            "avg_sector3_seconds"
        ],
        var_name="Sector",
        value_name="Average Sector Time (s)"
    )
    melted["Sector"] = melted["Sector"].map({
        "avg_sector1_seconds": "Sector 1",
        "avg_sector2_seconds": "Sector 2",
        "avg_sector3_seconds": "Sector 3"
    })

    driver_order = (
        sector_df
        .assign(total=sector_df[
            [
                "avg_sector1_seconds",
                "avg_sector2_seconds",
                "avg_sector3_seconds"
            ]
        ].sum(axis=1))
        .sort_values("total", ascending=False)["driver"]
        .tolist()
    )

    fig = px.bar(
        melted,
        x="Average Sector Time (s)",
        y="driver",
        color="Sector",
        orientation="h",
        barmode="stack",
        color_discrete_sequence=[ACCENT, ACCENT_LIGHT, "#e8edf5"],
        category_orders={"driver": driver_order},
        labels={"driver": ""}
    )
    style_figure(fig, height=430, showlegend=True)
    fig.update_layout(
        barmode="stack",
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02}
    )
    st.plotly_chart(fig, width="stretch")


def render_relative_pace_heatmap(season_value):

    rows = get_race_pace_matrix(season_value)
    if not rows:
        st.info(
            "No race pace matrix available for this season. "
            "Lap telemetry is available from 2023 onwards."
        )
        return

    matrix_df = pd.DataFrame(rows)
    matrix_df["avg_lap_seconds"] = pd.to_numeric(
        matrix_df["avg_lap_seconds"], errors="coerce"
    )

    round_names = (
        matrix_df[["round_number", "race_name"]]
        .drop_duplicates()
        .sort_values("round_number")
    )
    round_labels = {
        row.round_number: row.race_name.replace(" Grand Prix", "")
        for row in round_names.itertuples()
    }

    pivot = matrix_df.pivot_table(
        index="driver",
        columns="round_number",
        values="avg_lap_seconds",
        aggfunc="mean"
    ).sort_index(axis=1)

    delta = pivot.sub(pivot.min(axis=0), axis=1)
    top_drivers = delta.mean(axis=1).nsmallest(12).index
    delta = delta.loc[top_drivers]

    x_labels = [
        round_labels.get(round_number, str(round_number))
        for round_number in delta.columns
    ]

    fig = go.Figure(data=go.Heatmap(
        z=delta.values,
        x=x_labels,
        y=delta.index.tolist(),
        colorscale=[
            [0.0, "#ff8c42"],
            [0.25, ACCENT],
            [0.6, "#641020"],
            [1.0, "#1a1014"]
        ],
        colorbar={
            "title": "Δ avg lap (s)",
            "thickness": 12,
            "len": 0.75
        },
        hovertemplate=(
            "%{y}<br>%{x}<br>"
            "+%{z:.3f}s vs best average lap"
            "<extra></extra>"
        ),
        zmin=0
    ))

    style_figure(fig, height=max(380, 28 * len(delta)))
    fig.update_layout(
        yaxis={"autorange": "reversed", "title": ""},
        xaxis={"title": "", "tickangle": -45}
    )
    st.plotly_chart(fig, width="stretch")


def render_pit_tab(season_value):

    constructor_rows = get_constructor_pit_stop_overall(season_value)

    if not constructor_rows:
        st.info("No pit stop data available for this selection.")
        return

    pit_df = pd.DataFrame(constructor_rows)
    for column in [
        "timed_stops",
        "avg_stationary_seconds",
        "median_stationary_seconds",
        "avg_pit_lane_seconds",
        "median_pit_lane_seconds"
    ]:
        pit_df[column] = pd.to_numeric(pit_df[column], errors="coerce")

    pit_df = pit_df.dropna(subset=["median_stationary_seconds"])

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**MEDIAN PIT STOP TIME BY CONSTRUCTOR**")
        chart_df = pit_df.sort_values(
            "median_stationary_seconds",
            ascending=False
        ).copy()
        chart_df["label"] = chart_df[
            "median_stationary_seconds"
        ].map(lambda value: f"{value:.2f}s")

        fig = px.bar(
            chart_df,
            x="median_stationary_seconds",
            y="constructor_name",
            orientation="h",
            text="label",
            color="median_stationary_seconds",
            color_continuous_scale=ACCENT_SCALE,
            hover_data={
                "timed_stops": True,
                "avg_stationary_seconds": True,
                "median_pit_lane_seconds": True
            },
            labels={
                "constructor_name": "",
                "median_stationary_seconds": "Median Pit Stop (s)",
                "timed_stops": "Timed Stops",
                "avg_stationary_seconds": "Avg Pit Stop (s)",
                "median_pit_lane_seconds": "Median Pit Lane (s)"
            }
        )
        style_figure(fig, height=max(380, 36 * len(chart_df)))
        fig.update_layout(coloraxis_showscale=False)
        fig.update_xaxes(title_text="Median Stationary Time (s)")
        st.plotly_chart(fig, width="stretch")

    with col2:
        st.markdown("**PIT STOP VS PIT LANE TIME**")
        fig = px.scatter(
            pit_df,
            x="median_stationary_seconds",
            y="median_pit_lane_seconds",
            size="timed_stops",
            color="constructor_name",
            hover_name="constructor_name",
            hover_data={
                "timed_stops": True,
                "avg_stationary_seconds": True,
                "avg_pit_lane_seconds": True
            },
            size_max=46,
            labels={
                "median_stationary_seconds": "Median Pit Stop (s)",
                "median_pit_lane_seconds": "Median Pit Lane (s)",
                "timed_stops": "Timed Stops",
                "avg_stationary_seconds": "Avg Pit Stop (s)",
                "avg_pit_lane_seconds": "Avg Pit Lane (s)",
                "constructor_name": "Constructor"
            }
        )
        style_figure(fig, height=max(380, 36 * len(pit_df)), showlegend=True)
        fig.update_layout(
            legend={
                "orientation": "h",
                "yanchor": "bottom",
                "y": -0.35,
                "x": 0
            }
        )
        fig.update_xaxes(title_text="Median Pit Stop Time (s)")
        fig.update_yaxes(title_text="Median Pit Lane Time (s)")
        st.plotly_chart(fig, width="stretch")

    st.markdown("**FASTEST PIT STOPS**")
    fastest_stops = get_fastest_pit_stops(season_value, limit=10)

    if not fastest_stops:
        st.info("No timed pit stops available for this selection.")
        return

    stops_df = pd.DataFrame(fastest_stops)
    display_df = stops_df[[
        "season",
        "race_name",
        "driver_name",
        "constructor_name",
        "lap",
        "stop_number",
        "stationary_seconds",
        "duration_seconds",
        "compound"
    ]].rename(columns={
        "season": "Season",
        "race_name": "Grand Prix",
        "driver_name": "Driver",
        "constructor_name": "Constructor",
        "lap": "Lap",
        "stop_number": "Stop",
        "stationary_seconds": "Pit Stop (s)",
        "duration_seconds": "Pit Lane (s)",
        "compound": "New Tyre"
    })

    st.dataframe(
        display_df,
        width="stretch",
        hide_index=True
    )
