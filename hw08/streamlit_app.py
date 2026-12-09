"""Wildcat Capital Insights — entry point.

Page config, load data once (cached), shared sidebar filters (stored with key= so they
persist across pages), then st.navigation. Run from hw08/:  streamlit run streamlit_app.py
"""
import streamlit as st

from wildcat import data

st.set_page_config(page_title="Wildcat Capital Insights", page_icon="📈", layout="wide")


@st.cache_data(show_spinner="Loading Wildcat Capital data…")
def load_tables():
    """Read the six raw CSVs once per server (the only place the files are read)."""
    return data.load_tables()


@st.cache_data(show_spinner="Building the monthly table…")
def load_monthly():
    """4,500-row month x tier x advisor table, built from the cached tables."""
    return data.build_monthly(load_tables())


@st.cache_data(show_spinner="Loading client snapshots…")
def load_clients():
    """Client-month rows for the Client Explorer and the advisor top-10 table."""
    return data.client_snapshots(load_tables())


monthly = load_monthly()
clients = load_clients()

# ---- Shared sidebar filters (all pages) -------------------------------------------------
years = sorted(int(y) for y in monthly["year"].unique())          # no blank year possible
tiers = sorted(monthly["client_tier"].unique())
regions = sorted(monthly["region"].unique())
st.session_state.setdefault("year", max(years))
st.session_state.setdefault("tiers", tiers)
st.session_state.setdefault("regions", regions)

with st.sidebar:
    st.header("Filters")
    st.selectbox("Year", years, key="year", help="AUM = December month-end; flows and fees = whole year")
    st.multiselect("Client tier", tiers, key="tiers")
    st.multiselect("Region", regions, key="regions", help="Advisor region")
    st.caption("These filters apply to every page.")

sel = st.session_state
m = monthly[monthly["client_tier"].isin(sel.tiers) & monthly["region"].isin(sel.regions)]
c = clients[clients["client_tier"].isin(sel.tiers) & clients["region"].isin(sel.regions)]
st.session_state["_ctx"] = {
    "year": int(sel.year), "tiers": list(sel.tiers), "regions": list(sel.regions),
    "n_tiers": len(tiers), "n_regions": len(regions),
    "monthly": m,          # filtered by tier + region, all years (growth needs last year)
    "clients": c,          # same filters, client-month grain
}

pages = [
    st.Page("app_pages/1_growth_overview.py", title="Growth Overview", icon="📊", default=True),
    st.Page("app_pages/2_advisor_explorer.py", title="Advisor Explorer", icon="🧑‍💼"),
    st.Page("app_pages/3_client_explorer.py", title="Client Explorer", icon="👤"),
    st.Page("app_pages/4_about.py", title="About", icon="ℹ️"),
]
st.navigation(pages).run()
