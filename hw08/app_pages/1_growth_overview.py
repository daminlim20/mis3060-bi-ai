"""Growth Overview — rebuilds Assignment 7 Page 1 (Growth Drivers): where did the year's AUM growth come from?"""
import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as M
from wildcat import ui

c = ui.ctx()
year, m = c["year"], c["monthly"]
cur = m[m["year"] == year]
ui.require(cur)

gs = M.growth_split(m, year)
st.title("Growth Overview")
st.subheader(M.growth_headline(gs, year))
ui.filter_caption()

# ---- KPI cards ---------------------------------------------------------------------------
k1, k2, k3, k4 = st.columns(4)
k1.metric("Ending AUM", M.money(gs["ending_aum"]),
          delta=None if gs["aum_yoy"] != gs["aum_yoy"] else f"{gs['aum_yoy']:+.1%} vs. {year - 1}",
          help="Sum of AUM at December month-end (a balance, never summed across months)", border=True)
k2.metric("Net Flows", M.money(gs["net_flows"]),
          help="Deposits − withdrawals in the year (dividends, trades and fees excluded)", border=True)
k3.metric("Market Change", M.money(gs["market_change"]),
          help="(Ending AUM − Ending AUM last year) − Net Flows. Everything not explained by new money", border=True)
k4.metric("Organic Growth", M.pct(gs["organic_growth"], 2),
          help="Net Flows ÷ Ending AUM last year", border=True)

if gs["aum_change"] != gs["aum_change"]:  # NaN: first year
    st.info(f"{year} is the first year in the data, so there is no prior-year balance to split growth into "
            "net flows and market change. Choose 2021–2024 to see the split.")
else:
    # ---- Flows vs. market bridge (waterfall drawn with based bars so each step has its own colour) ----
    nf, mk, chg = gs["net_flows"], gs["market_change"], gs["aum_change"]
    steps = ["Net flows", "Market change", f"AUM change {year}"]
    vals = [nf, mk, chg]
    bases = [0, nf, 0]
    colors = [ui.ACCENT, ui.NEUTRAL, ui.TEXT]
    fig = go.Figure(go.Bar(
        x=steps, y=[v / 1e6 for v in vals], base=[b / 1e6 for b in bases], marker_color=colors,
        text=[M.money(v) for v in vals], textposition="outside", cliponaxis=False,
        hovertemplate="%{x}: %{text}<extra></extra>"))
    share = mk / chg if chg else float("nan")
    title = (f"{share:.0%} of the {M.money(chg)} change came from markets, not new money"
             if chg > 0 else f"AUM changed {M.money(chg)}: markets {M.money(mk)}, new money {M.money(nf)}")
    fig.update_layout(title=title, showlegend=False)
    fig.update_yaxes(title="$M", rangemode="tozero", showgrid=True, gridcolor="#EEE",
                     zeroline=True, zerolinecolor=ui.TEXT)
    st.plotly_chart(ui.style(fig, 380), width="stretch")

    # ---- Same split by tier and by region ---------------------------------------------------
    t = M.split_by(m, year, "client_tier")
    r = M.split_by(m, year, "region")
    left, right = st.columns(2)
    if not t.empty:
        left.plotly_chart(ui.growth_bars(t, "client_tier", M.split_headline(t, "client_tier")), width="stretch")
    if not r.empty:
        right.plotly_chart(ui.growth_bars(r, "region", M.split_headline(r, "region")), width="stretch")

# ---- AUM trend ---------------------------------------------------------------------------
trend = m.groupby("period", as_index=False).agg(aum=("aum", "sum"), year=("year", "first"), month=("month", "first"))
trend["date"] = trend["year"].astype(str) + "-" + trend["month"].astype(str).str.zfill(2)
fig = go.Figure()
fig.add_scatter(x=trend["date"], y=trend["aum"] / 1e9, mode="lines", line=dict(color=ui.NEUTRAL, width=2),
                name="All years", hovertemplate="%{x}: $%{y:.2f}B<extra></extra>")
yr = trend[trend["year"] == year]
fig.add_scatter(x=yr["date"], y=yr["aum"] / 1e9, mode="lines+markers", line=dict(color=ui.ACCENT, width=3),
                name=str(year), hovertemplate="%{x}: $%{y:.2f}B<extra></extra>")
first, last = trend["aum"].iloc[0], trend["aum"].iloc[-1]
dec = trend[trend["month"] == 12].set_index("year")["aum"]
down = [str(y) for y, d in dec.diff().items() if d < 0]
fig.update_layout(title=f"Month-end AUM went from {M.money(first)} to {M.money(last)} since "
                        f"{trend['date'].iloc[0][:4]}" + (f"; it fell in {', '.join(down)}" if down else ""))
fig.update_yaxes(title="Month-end AUM ($B)", rangemode="tozero", showgrid=True, gridcolor="#EEE")
fig.update_xaxes(nticks=10)
st.plotly_chart(ui.style(fig, 340), width="stretch")

st.caption("**How to read Market Change:** it is everything not explained by net new money — investment "
           "performance *plus* dividends, fees and other cash effects. It is not a pure market return. "
           "Region = the advisor's region.")
