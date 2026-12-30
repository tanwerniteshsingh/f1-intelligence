import streamlit as st


BACKGROUND = "#080b10"
PANEL = "#0d121a"
CARD = "#151c27"
ACCENT = "#ed1834"
ACCENT_LIGHT = "#ff8c42"
TEXT = "#e8edf5"
MUTED = "#8795a8"
GRID = "#1d2633"

ACCENT_SCALE = ["#641020", ACCENT, ACCENT_LIGHT]

COMPOUND_COLORS = {
    "SOFT": "#ed1834",
    "MEDIUM": "#ff8c42",
    "HARD": "#e8edf5",
    "INTERMEDIATE": "#3cb371",
    "WET": "#2f7de1"
}


def style_figure(fig, height=None, showlegend=False, margin=None):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor=BACKGROUND,
        plot_bgcolor=BACKGROUND,
        font={
            "family": "Rajdhani, sans-serif",
            "color": TEXT,
            "size": 13
        },
        title={
            "font": {
                "family": "Orbitron, sans-serif",
                "size": 14,
                "color": "#ffffff"
            }
        },
        showlegend=showlegend,
        legend={
            "bgcolor": "rgba(0,0,0,0)",
            "font": {"size": 12}
        },
        hoverlabel={
            "bgcolor": CARD,
            "bordercolor": ACCENT,
            "font": {"family": "Rajdhani, sans-serif", "color": TEXT}
        },
        margin=margin or {"l": 20, "r": 20, "t": 50, "b": 20}
    )

    if height is not None:
        fig.update_layout(height=height)

    fig.update_xaxes(
        gridcolor=GRID,
        zerolinecolor=GRID,
        linecolor=GRID,
        tickfont={"color": MUTED}
    )
    fig.update_yaxes(
        gridcolor=GRID,
        zerolinecolor=GRID,
        linecolor=GRID,
        tickfont={"color": MUTED}
    )

    return fig


def render_metric_cards(metrics, columns=4):
    cols = st.columns(columns)

    for col, metric in zip(cols, metrics):
        label = metric[0]
        value = metric[1]
        subtitle = metric[2] if len(metric) > 2 else ""

        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">{label}</div>
                <div class="metric-value">{value}</div>
                <div class="metric-sub">{subtitle}</div>
            </div>
            """, unsafe_allow_html=True)


def render_section_label(text):
    st.markdown(
        f"<div class='section-label'>{text}</div>",
        unsafe_allow_html=True
    )
