"""Client Explorer — new beyond Power BI: filter clients, download the list, see one client vs. its benchmark."""
import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as M
from wildcat import ui

c = ui.ctx()
year, clients = c["year"], c["clients"]
yc = clients[clients["year"] == year]
ui.require(yc)
last = yc[yc["period"] == yc["period"].max()].copy()   # balances at the year's last month

st.title("Client Explorer")
ui.filter_caption()

# ---- Page-specific filters -------------------------------------------------------------------
BANDS = {"$0": 0, "$250K": 250e3, "$500K": 500e3, "$1M": 1e6, "$5M": 5e6, "$10M": 10e6,
         "$25M": 25e6, "$50M": 50e6, "$100M+": float("inf")}
risks = sorted(clients["risk_profile"].unique())
st.session_state.setdefault("cx_risk", risks)
st.session_state.setdefault("cx_aum", ("$0", "$100M+"))
f1, f2, f3 = st.columns([2, 2, 1])
f1.multiselect("Risk profile", risks, key="cx_risk")
f2.select_slider("Ending AUM range", options=list(BANDS), key="cx_aum")
excl = f3.checkbox("Hide suspect-return clients", value=False, key="cx_excl",
                   help="Removes clients flagged is_return_suspect = 1 from the list. Off by default: their AUM "
                        "still counts, as everywhere else in the app; alpha always excludes them.")
name_q = st.text_input("Search client name", key="cx_name", placeholder="e.g. Shelton")

lo, hi = BANDS[st.session_state.cx_aum[0]], BANDS[st.session_state.cx_aum[1]]
sel = last[last["risk_profile"].isin(st.session_state.cx_risk) & last["aum"].between(lo, hi)]
if excl:
    sel = sel[sel["is_return_suspect"] == 0]
if name_q:
    sel = sel[sel["client_name"].str.contains(name_q, case=False, na=False)]
if sel.empty:
    st.warning("No clients match these filters. Widen the risk profile or AUM range, or clear the search.")
    st.stop()

ok = sel[sel["is_return_suspect"] == 0]
alpha = M.client_alpha(sel)                       # tested in metrics.py; suspect returns excluded
beat = (ok["active_alpha_ytd"] > 0).mean() if len(ok) else float("nan")
st.subheader(f"{len(sel):,} clients hold {M.money(sel['aum'].sum())}; "
             f"{M.pct(beat, 0)} beat their benchmark in {year}")
k1, k2, k3 = st.columns(3)
k1.metric("Clients in list", f"{len(sel):,}", border=True)
k2.metric("Ending AUM of list", M.money(sel["aum"].sum()), border=True)
k3.metric(f"AUM-weighted alpha · {M.alpha_signal(alpha)}", M.pct(alpha, 2), border=True,
          help="Suspect returns are always excluded from alpha")

# ---- Client list + download ------------------------------------------------------------------
out = sel.sort_values("aum", ascending=False)[[
    "client_id", "client_name", "client_tier", "risk_profile", "advisor_name", "region", "benchmark_name",
    "aum", "return_ytd", "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect"]]
show = out.assign(aum_m=out["aum"] / 1e6, ret=out["return_ytd"] * 100,
                  bm=out["benchmark_return_ytd"] * 100, alpha=out["active_alpha_ytd"] * 100,
                  suspect=out["is_return_suspect"].astype(bool))
st.dataframe(
    show[["client_name", "client_tier", "risk_profile", "advisor_name", "region", "benchmark_name",
          "aum_m", "ret", "bm", "alpha", "suspect"]],
    hide_index=True, width="stretch", height=360,
    column_config={
        "client_name": "Client", "client_tier": "Tier", "risk_profile": "Risk profile",
        "advisor_name": "Advisor", "region": "Region", "benchmark_name": "Benchmark",
        "aum_m": st.column_config.NumberColumn("Ending AUM", format="$%.2fM"),
        "ret": st.column_config.NumberColumn("Return YTD", format="%+.2f%%"),
        "bm": st.column_config.NumberColumn("Benchmark YTD", format="%+.2f%%"),
        "alpha": st.column_config.NumberColumn("Alpha YTD", format="%+.2f%%"),
        "suspect": st.column_config.CheckboxColumn("Suspect return"),
    },
)
st.download_button("Download this list (CSV)", out.to_csv(index=False).encode("utf-8"),
                   file_name=f"wildcat_clients_{year}.csv", mime="text/csv")

# ---- One client: return vs. benchmark -------------------------------------------------------
st.divider()
ids = out["client_id"].tolist()
label = dict(zip(out["client_id"], out["client_name"] + " — " + out["advisor_name"]))
if st.session_state.get("cx_pick") not in ids:
    st.session_state["cx_pick"] = ids[0]
cid = st.selectbox("Client detail", ids, key="cx_pick", format_func=lambda i: label[i])
hist = yc[yc["client_id"] == cid].sort_values("month")
r = hist.iloc[-1]
gap = r["return_ytd"] - r["benchmark_return_ytd"]
st.subheader(f"{r['client_name']} {'beat' if gap > 0 else 'trailed'} the {r['benchmark_name']} "
             f"by {abs(gap) * 100:.2f} pts in {year}")
if r["is_return_suspect"] == 1:
    st.warning("This client's return is flagged as suspect: it is excluded from every alpha figure in the app.")
d1, d2, d3, d4 = st.columns(4)
d1.metric("Ending AUM", M.money(r["aum"]), border=True)
d2.metric("Return YTD", M.pct(r["return_ytd"], 2), border=True)
d3.metric("Benchmark YTD", M.pct(r["benchmark_return_ytd"], 2), border=True)
d4.metric("Alpha YTD", M.pct(r["active_alpha_ytd"], 2), border=True,
          help=f"{r['client_tier']} client · {r['risk_profile']} risk profile")

fig = go.Figure()
fig.add_scatter(x=hist["month"], y=hist["benchmark_return_ytd"] * 100, name=r["benchmark_name"],
                mode="lines", line=dict(color=ui.NEUTRAL, dash="dash"),
                hovertemplate="Month %{x}: %{y:+.2f}%<extra></extra>")
fig.add_scatter(x=hist["month"], y=hist["return_ytd"] * 100, name="Client", mode="lines+markers",
                line=dict(color=ui.ACCENT, width=3), hovertemplate="Month %{x}: %{y:+.2f}%<extra></extra>")
fig.update_layout(title=f"Year-to-date return vs. benchmark, {year}")
fig.update_xaxes(title="Month", tickmode="array", tickvals=list(range(1, 13)),
                 ticktext=["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
fig.update_yaxes(title="Return YTD (%)", zeroline=True, zerolinecolor=ui.TEXT, showgrid=True, gridcolor="#EEE")
st.plotly_chart(ui.style(fig, 360), width="stretch")
