"""Shared Streamlit helpers for the pages: filter context, captions, empty states, chart style.

KPI logic lives in wildcat/metrics.py (no Streamlit there); this file is presentation only.
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ACCENT = "#0B3D91"   # Wildcat navy: the one accent colour (net flows / the selected item)
NEUTRAL = "#A6ADB4"  # grey for context series (market change, last year, other bars)
TEXT = "#33414C"


def ctx() -> dict:
    """Shared data and filter values set by streamlit_app.py on every run."""
    return st.session_state["_ctx"]


def filter_caption() -> None:
    """Show the active shared filters under the page title (required on every page)."""
    c = ctx()
    tiers = ", ".join(c["tiers"]) if len(c["tiers"]) < c["n_tiers"] else "all tiers"
    regions = ", ".join(c["regions"]) if len(c["regions"]) < c["n_regions"] else "all regions"
    st.caption(f"Filters: **{c['year']}** · {tiers} · {regions} · AUM at December month-end · "
               "flows and fees summed over the year")


def require(df: pd.DataFrame, what: str = "this filter combination") -> None:
    """Empty state: warn and stop the page when there is nothing to show (no traceback, no empty chart)."""
    if df is None or df.empty or ("clients" in df and df["clients"].sum() == 0):
        st.warning(f"No data for {what}. Widen the filters in the sidebar (Year, Client tier, Region).")
        st.stop()


def style(fig: go.Figure, height: int = 360) -> go.Figure:
    """Clean Week 11 chart style: white background, light grid, no chart junk."""
    fig.update_layout(
        template="simple_white",
        height=height,
        margin=dict(l=10, r=30, t=50, b=10),
        font=dict(color=TEXT, size=13),
        title_font=dict(size=16),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1),
        hoverlabel=dict(bgcolor="white"),
    )
    return fig


def growth_bars(split: pd.DataFrame, col: str, title: str) -> go.Figure:
    """Horizontal stacked bars (Net Flows accent + Market Change grey), sorted by AUM change, from zero."""
    order = split[col].tolist()[::-1]  # largest change on top
    fig = go.Figure()
    fig.add_bar(y=split[col], x=split["net_flows"] / 1e6, orientation="h", name="Net flows (new money)",
                marker_color=ACCENT, hovertemplate="%{y}: $%{x:,.1f}M net flows<extra></extra>")
    fig.add_bar(y=split[col], x=split["market_change"] / 1e6, orientation="h", name="Market change",
                marker_color=NEUTRAL, hovertemplate="%{y}: $%{x:,.1f}M market change<extra></extra>")
    for _, r in split.iterrows():
        right = max(r["aum_change"], r["net_flows"], 0) / 1e6
        label = f"${r['aum_change'] / 1e6:,.0f}M" + (
            "" if pd.isna(r["flow_share"]) else f" · {r['flow_share']:.1%} new money")
        fig.add_annotation(x=right, y=r[col], text=label,
                           showarrow=False, xanchor="left", xshift=6, font=dict(size=12, color=TEXT))
    fig.update_layout(barmode="relative", title=title.replace("; ", ";<br>", 1),
                      legend=dict(orientation="h", yanchor="top", y=-0.35, xanchor="left", x=0))
    fig.update_yaxes(categoryorder="array", categoryarray=order, title=None)
    xmax = max(split[["aum_change", "net_flows"]].max().max(), 0) / 1e6
    xmin = min(split[["market_change", "net_flows", "aum_change"]].min().min(), 0) / 1e6
    fig.update_xaxes(title="AUM change ($M)", range=[xmin * 1.05, xmax * 1.6 + 1], zeroline=True,
                     zerolinecolor=TEXT, showgrid=True, gridcolor="#EEE")
    height = 200 + 55 * len(split)
    fig = style(fig, height=height)
    plot_px = height - 75 - 95          # plot area = height - top margin - bottom margin
    fig.update_layout(legend=dict(orientation="h", yanchor="top", y=-62 / plot_px, xanchor="left", x=0),
                      margin=dict(t=75, b=95), title_font=dict(size=15))
    return fig
