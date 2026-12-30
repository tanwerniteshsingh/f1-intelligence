import logging
import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.config import get_setting
from app.data_access import get_overview_stats
from database.connection import check_connection
from app.pages.dashboard import show_dashboard
from app.pages.driver_intelligence import show_driver_intelligence
from app.pages.constructor_intelligence import show_constructor_intelligence
from app.pages.race_archive import show_race_archive
from app.pages.ai_race_engineer import show_ai_race_engineer

logger = logging.getLogger(__name__)


@st.cache_data(ttl=60, show_spinner=False)
def database_status():
    return check_connection()


# -----------------------------
# PAGE CONFIGURATION
# -----------------------------

st.set_page_config(
    page_title="F1 Intelligence",
    page_icon="🏎️",
    layout="wide",
    initial_sidebar_state="expanded"
)


# -----------------------------
# CUSTOM DESIGN
# -----------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@400;500;600;700;800&family=Rajdhani:wght@400;500;600;700&display=swap');

.stApp {
    background: #080b10;
    color: #e8edf5;
    font-family: 'Rajdhani', sans-serif;
}

header[data-testid="stHeader"] {
    background: transparent;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1500px;
}

h1, h2, h3 {
    font-family: 'Orbitron', sans-serif !important;
}

h1 {
    color: #ffffff;
    letter-spacing: 3px;
}

section[data-testid="stSidebar"] {
    background: #0d121a;
    border-right: 1px solid #252d3a;
}

/* Hide Streamlit's auto-generated pages nav; navigation is handled by the custom radio menu below. */
section[data-testid="stSidebar"] nav[data-testid="stSidebarNav"],
nav[data-testid="stSidebarNav"] {
    display: none !important;
}

section[data-testid="stSidebar"] * {
    color: #dce3ed;
}

.hero {
    background: linear-gradient(110deg, #171d29 0%, #10151e 60%, #261016 100%);
    border: 1px solid #343d4c;
    border-left: 4px solid #ed1834;
    border-radius: 12px;
    padding: 32px;
    margin-bottom: 28px;
}

.hero-label {
    color: #ed1834;
    font-family: 'Orbitron', sans-serif;
    font-size: 12px;
    letter-spacing: 4px;
}

.hero-title {
    color: white;
    font-family: 'Orbitron', sans-serif;
    font-size: 34px;
    font-weight: 800;
    margin-top: 12px;
}

.hero-description {
    color: #aab5c5;
    font-size: 18px;
}

.metric-card {
    background: linear-gradient(145deg, #151c27, #0d121a);
    border: 1px solid #293444;
    border-left: 3px solid #ed1834;
    border-radius: 10px;
    padding: 20px;
    min-height: 120px;
    transition: transform 0.15s ease, border-color 0.15s ease;
}

.metric-card:hover {
    transform: translateY(-2px);
    border-color: #ed1834;
}

.metric-label {
    color: #8795a8;
    font-size: 12px;
    letter-spacing: 2px;
    font-weight: 700;
}

.metric-value {
    color: #ffffff;
    font-family: 'Orbitron', sans-serif;
    font-size: 24px;
    font-weight: 700;
    margin-top: 10px;
    letter-spacing: 1px;
}

.metric-sub {
    color: #8795a8;
    font-size: 13px;
    margin-top: 6px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}

.section-spacer {
    height: 22px;
}

div[data-testid="stTabs"] button {
    font-family: 'Orbitron', sans-serif !important;
    font-size: 12px !important;
    letter-spacing: 2px !important;
    color: #8795a8 !important;
}

div[data-testid="stTabs"] button[aria-selected="true"] {
    color: #ed1834 !important;
}

div[data-testid="stTabs"] div[role="tablist"] {
    border-bottom: 1px solid #252d3a;
}

div[data-testid="stDataFrame"] {
    border: 1px solid #252d3a;
    border-radius: 8px;
    overflow: hidden;
}

div[data-testid="stPlotlyChart"] {
    border: 1px solid #1d2633;
    border-radius: 10px;
    padding: 6px;
    background: #080b10;
}

section[data-testid="stSidebar"] div[role="radiogroup"] label {
    padding: 8px 10px;
    border-radius: 6px;
    border-left: 3px solid transparent;
    transition: background 0.15s ease;
}

section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
    background: #151c27;
    border-left-color: #ed1834;
}

.section-label {
    color: #ed1834;
    font-family: 'Orbitron', sans-serif;
    font-size: 13px;
    letter-spacing: 3px;
    margin-top: 35px;
    margin-bottom: 15px;
}

.stButton > button {
    background: #ed1834;
    color: white;
    border: none;
    border-radius: 5px;
    font-family: 'Orbitron', sans-serif;
    font-size: 12px;
}

.stButton > button:hover {
    background: #ff3450;
    color: white;
    border: none;
}
</style>
""", unsafe_allow_html=True)


# -----------------------------
# SIDEBAR NAVIGATION
# -----------------------------

with st.sidebar:
    st.markdown("## 🏎️ F1 INTEL")
    st.caption("MOTORSPORT DATA SYSTEM")
    st.divider()

    page = st.radio(
        "NAVIGATION",
        [
            "Overview",
            "Driver Intelligence",
            "Constructor Intelligence",
            "Race Archive",
            "AI Race Engineer"
        ]
    )

    st.divider()
    st.caption("SYSTEM STATUS")
    st.markdown("🟢 APPLICATION ONLINE")
    db_connected, _ = database_status()
    if db_connected:
        st.markdown("🟢 DATABASE CONNECTED")
    else:
        st.markdown("🔴 DATABASE OFFLINE")


# -----------------------------
# MAIN HEADER
# -----------------------------

st.markdown("""
<div class="hero">
    <div class="hero-label">FORMULA 1 // DATA INTELLIGENCE</div>
    <div class="hero-title">RACE BEYOND THE NUMBERS.</div>
    <div class="hero-description">
        Explore the history, performance and intelligence
        behind Formula 1.
    </div>
</div>
""", unsafe_allow_html=True)


# -----------------------------
# SEASON SELECTOR
# -----------------------------

col1, col2 = st.columns([1, 3])

with col1:
    selected_season = st.selectbox(
        "SELECT SEASON",
        ["All Seasons"] + list(range(2026, 1949, -1))
    )

with col2:
    st.markdown(
        f"""
        <div class='section-label'>
            CURRENT VIEW // {selected_season}
        </div>
        """,
        unsafe_allow_html=True
    )


def show_data_error():
    if not get_setting("DATABASE_URL"):
        st.error(
            "Database is not configured. Set the DATABASE_URL environment "
            "variable (or add it to .env) and reload the app."
        )
    else:
        logger.exception("Application page failed to load data")
        st.error(
            "Could not load data from the database. Check that the database "
            "is running, reachable and initialised with the schema and views."
        )


# -----------------------------
# PAGE CONTENT
# -----------------------------

try:
    if page == "Overview":
        st.markdown(
            "<div class='section-label'>DATA COVERAGE</div>",
            unsafe_allow_html=True
        )

        stats = get_overview_stats(
            None if selected_season == "All Seasons"
            else selected_season
        )

        metrics = [
            ("TOTAL SEASONS", stats["total_seasons"]),
            ("TOTAL RACES", f'{stats["total_races"]:,}'),
            ("TOTAL DRIVERS", f'{stats["total_drivers"]:,}'),
            ("TOTAL CONSTRUCTORS", stats["total_constructors"])
        ]

        cols = st.columns(4)

        for col, (label, value) in zip(cols, metrics):
            with col:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-label">{label}</div>
                    <div class="metric-value">{value}</div>
                </div>
                """, unsafe_allow_html=True)

        show_dashboard(selected_season)

    elif page == "Driver Intelligence":
        show_driver_intelligence(selected_season)

    elif page == "Constructor Intelligence":
        show_constructor_intelligence(selected_season)

    elif page == "Race Archive":
        show_race_archive(selected_season)

    elif page == "AI Race Engineer":
        show_ai_race_engineer()
except Exception:
    show_data_error()
