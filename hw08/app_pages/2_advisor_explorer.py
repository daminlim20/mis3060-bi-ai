"""Advisor Explorer — extends Assignment 7 Page 2: scorecard for every advisor, then drill into one."""
import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as M
from wildcat import ui

c = ui.ctx()
year, m, clients = c["year"], c["monthly"], c["clients"]
cur = m[m["year"] == year]
ui.require(cur)

# Firm benchmark = the firm under the same filters, so the gap reflects pricing, not client mix
firm_rate = M.fee_yield_bps(cur)
sc = M.advisor_scorecard(m, year)          # gap and flag come from metrics.py (one tested definition)
ui.require(sc, "any advisor with clients under these filters")

below = sc[sc["flag"] == "Below firm"]
st.title("Advisor Explorer")
n_adv = f"{len(sc)} advisor{'s' if len(sc) != 1 else ''}"
if len(below):
    st.subheader(f"{n_adv}; {len(below)} charge{'s' if len(below) == 1 else ''} 3+ bps below "
                 f"the firm fee yield of {M.bps(firm_rate)}")
else:
    st.subheader(f"{n_adv}; none charges 3+ bps below the firm fee yield of {M.bps(firm_rate)}")
ui.filter_caption()

# ---- Scorecard ---------------------------------------------------------------------------
view = sc.assign(ending_aum_m=sc["ending_aum"] / 1e6, aum_yoy_pct=sc["aum_yoy"] * 100, alpha_pct=sc["alpha"] * 100)
st.dataframe(
    view[["advisor", "region", "ending_aum_m", "aum_yoy_pct", "clients", "fee_yield_bps",
          "gap_vs_firm_bps", "alpha_pct", "flag"]],
    hide_index=True, width="stretch",
    column_config={
        "advisor": st.column_config.TextColumn("Advisor"),
        "region": st.column_config.TextColumn("Region"),
        "ending_aum_m": st.column_config.ProgressColumn(
            "Ending AUM", format="$%.1fM", min_value=0, max_value=float(view["ending_aum_m"].max())),
        "aum_yoy_pct": st.column_config.NumberColumn("AUM YoY", format="%+.1f%%"),
        "clients": st.column_config.NumberColumn("Clients", format="%d"),
        "fee_yield_bps": st.column_config.NumberColumn("Fee yield", format="%.1f bps"),
        "gap_vs_firm_bps": st.column_config.NumberColumn("Gap vs. firm", format="%+.1f bps",
                                                         help=f"Advisor fee yield − firm fee yield under the same filters ({firm_rate:.1f} bps)"),
        "alpha_pct": st.column_config.NumberColumn("AUM-weighted alpha", format="%+.2f%%"),
        "flag": st.column_config.TextColumn("Flag", help="Below/Above firm = 3+ bps away from the firm fee yield"),
    },
)

# Sorted diverging bar of the gap, one accent for flagged advisors
g = sc.sort_values("gap_vs_firm_bps")
fig = go.Figure(go.Bar(
    x=g["gap_vs_firm_bps"], y=g["advisor"], orientation="h",
    marker_color=[ui.ACCENT if f == "Below firm" else ui.NEUTRAL for f in g["flag"]],
    text=[f"{v:+.1f}" for v in g["gap_vs_firm_bps"]], textposition="outside", cliponaxis=False,
    hovertemplate="%{y}: %{x:+.1f} bps vs. firm<extra></extra>"))
fig.update_layout(title="Fee yield gap vs. firm (bps): navy = 3+ bps below the firm")
fig.update_xaxes(title="bps vs. firm", zeroline=True, zerolinecolor=ui.TEXT, showgrid=True, gridcolor="#EEE")
fig.update_yaxes(categoryorder="array", categoryarray=g["advisor"].tolist(), title=None)
with st.expander("Chart: fee yield gap by advisor", expanded=False):
    st.plotly_chart(ui.style(fig, 140 + 22 * len(g)), width="stretch")

# ---- Drill into one advisor ----------------------------------------------------------------
st.divider()
names = sc["advisor"].tolist()
if st.session_state.get("advisor_pick") not in names:
    st.session_state["advisor_pick"] = names[0]
pick = st.selectbox("Drill into an advisor", names, key="advisor_pick")
row = sc[sc["advisor"] == pick].iloc[0]
am = m[m["advisor_id"] == row["advisor_id"]]
gs = M.growth_split(am, year)
st.subheader(f"{pick} ({row['region']}): {M.money(gs['ending_aum'])} AUM, "
             f"{M.pct(gs['aum_yoy'])} vs. {year - 1}, alpha {M.alpha_signal(row['alpha']).lower()}")

k1, k2, k3, k4 = st.columns(4)
k1.metric("Ending AUM", M.money(gs["ending_aum"]),
          delta=None if gs["aum_yoy"] != gs["aum_yoy"] else f"{gs['aum_yoy']:+.1%} YoY", border=True)
k2.metric("Clients", f"{int(row['clients']):,}", border=True)
k3.metric("Fee yield", M.bps(row["fee_yield_bps"]), delta=f"{row['gap_vs_firm_bps']:+.1f} bps vs. firm",
          delta_color="off", border=True)
k4.metric(f"AUM-weighted alpha · {M.alpha_signal(row['alpha'])}", M.pct(row["alpha"], 2), border=True,
          help="Suspect returns excluded. Outperforming ≥ +2%, Lagging ≤ −2%, else In line")

# Trend: this year vs. last year, by month
tr = am.groupby(["year", "month"], as_index=False)["aum"].sum()
fig = go.Figure()
ly = tr[tr["year"] == year - 1]
if not ly.empty:
    fig.add_scatter(x=ly["month"], y=ly["aum"] / 1e6, name=str(year - 1), mode="lines",
                    line=dict(color=ui.NEUTRAL, dash="dash"), hovertemplate="Month %{x}: $%{y:,.1f}M<extra></extra>")
ty = tr[tr["year"] == year]
fig.add_scatter(x=ty["month"], y=ty["aum"] / 1e6, name=str(year), mode="lines+markers",
                line=dict(color=ui.ACCENT, width=3), hovertemplate="Month %{x}: $%{y:,.1f}M<extra></extra>")
fig.update_layout(title=f"{pick}'s month-end AUM in {year} vs. {year - 1}")
fig.update_xaxes(title="Month", tickmode="array", tickvals=list(range(1, 13)),
                 ticktext=["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
fig.update_yaxes(title="AUM ($M)", rangemode="tozero", showgrid=True, gridcolor="#EEE")

# Top 10 clients (names, not IDs) at the year's last month
ac = clients[(clients["advisor_id"] == row["advisor_id"]) & (clients["year"].isin([year, year - 1]))]
last = ac[ac["period"] == ac.loc[ac["year"] == year, "period"].max()]
prev = ac[ac["period"] == ac.loc[ac["year"] == year - 1, "period"].max()].set_index("client_id")["aum"] \
    if (ac["year"] == year - 1).any() else None
top = last.nlargest(10, "aum").copy()
top["aum_m"] = top["aum"] / 1e6
top["yoy"] = (top["aum"] / top["client_id"].map(prev) - 1) * 100 if prev is not None else float("nan")
top["alpha"] = top["active_alpha_ytd"].where(top["is_return_suspect"] == 0) * 100   # suspect -> blank

left, right = st.columns([1, 1])
left.plotly_chart(ui.style(fig, 360), width="stretch")
with right:
    st.markdown(f"**Top 10 clients of {pick} by Ending AUM**")
    st.dataframe(
        top[["client_name", "client_tier", "risk_profile", "aum_m", "yoy", "alpha"]],
        hide_index=True, width="stretch",
        column_config={
            "client_name": "Client", "client_tier": "Tier", "risk_profile": "Risk profile",
            "aum_m": st.column_config.NumberColumn("Ending AUM", format="$%.2fM"),
            "yoy": st.column_config.NumberColumn("AUM YoY", format="%+.1f%%"),
            "alpha": st.column_config.NumberColumn("Alpha YTD", format="%+.2f%%",
                                                   help="Blank = suspect return, excluded"),
        },
    )
