"""ICE 14 Task 5: Final Trades scorecard (Streamlit).

Scores the 2025 CNBC Halftime Report "Final Trades" picks against SPY over the long run.
All numbers come from the functions in market.py; app.py only filters and displays them.
Run with:  streamlit run app.py
"""
from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import market as m

BLUE, ORANGE, GRAY = "#2a6fdb", "#e8833a", "#8a8f98"

st.set_page_config(page_title="Final Trades Scorecard", page_icon="📈", layout="wide")


# ---------- helpers ----------
def money(x: float) -> str:
    """$1,234 or -$1,041 (minus sign before the dollar sign)."""
    return f"-${abs(x):,.0f}" if x < 0 else f"${x:,.0f}"


def pct(x: float, sign: bool = True) -> str:
    if pd.isna(x):
        return "n/a"
    return f"{x:+.1%}" if sign else f"{x:.1%}"


def plain(text: str):
    """A plain-English summary box under a chart (only when the sidebar switch is on)."""
    if explain:
        with st.container(border=True):
            st.markdown("💡 **In plain English:** " + text)


@st.cache_data(ttl=6 * 60 * 60, show_spinner="Loading prices...")   # remember the result for 6 hours
def load_all(live: bool):
    trades = m.load_trades()
    tickers = sorted(set(trades["ticker"]) | {m.BENCH})
    end = (date.today() + timedelta(days=1)).isoformat()
    prices, source = m.get_prices(tickers, m.PRICE_START, end, live=live)
    return trades, prices, source


@st.cache_data(ttl=6 * 60 * 60)
def returns_for(trades, prices, days):
    return m.mention_returns(trades, prices, days), m.skipped_mentions(trades, prices, days)


@st.cache_data(ttl=6 * 60 * 60)
def curves_for(trades, prices):
    return m.holding_curve(trades, prices), m.portfolio_curve(trades, prices)


# ---------- sidebar ----------
with st.sidebar:
    st.header("⚙️ Settings")

    st.subheader("Holding period")
    horizon_label = st.selectbox("Sell the pick after", list(m.HORIZONS), index=2, label_visibility="collapsed")
    horizon_days = m.HORIZONS[horizon_label]

    st.subheader("Analysts")
    trades_all, prices, source = load_all(st.session_state.get("live", False))
    analysts = sorted(trades_all["guest"].unique())
    counts = trades_all["guest"].value_counts()
    mode = st.radio("Analysts", ["All analysts", "Choose analysts"], horizontal=True,
                    label_visibility="collapsed")
    if mode == "All analysts":
        chosen = analysts
        st.caption(f"All {len(analysts)} analysts · {len(trades_all)} mentions")
    else:
        chosen = st.multiselect("Pick one or more", analysts, placeholder="Type a name...",
                                format_func=lambda g: f"{g} ({counts[g]})")

    st.subheader("Help")
    explain = st.toggle("Explain in plain English", value=True,
                        help="Adds a short, plain-English summary under each chart.")

    st.divider()
    with st.expander("Data source"):
        live = st.toggle("Try live prices (Yahoo Finance)", value=False, key="live",
                         help="About 300 tickers: the download is slow. Falls back to the snapshot if it fails.")
        st.caption(f"Using: {source}\n\nLast price date: {prices['date'].max():%Y-%m-%d}")

# ---------- title and captions ----------
st.title("📈 CNBC Halftime Report Final Trades: do the 2025 picks beat the market?")
st.caption("Independent student project, not affiliated with or endorsed by CNBC. "
           "$1,000 into every 2025 Final Trade, bought at the close on the episode date (or the next "
           "trading day) and compared with SPY bought and sold on the same dates.")

trades = trades_all[trades_all["guest"].isin(chosen)]
last_price = prices["date"].max().date()

if trades.empty:
    st.warning("No mentions match the filters. Select at least one analyst in the sidebar.")
    st.info("Educational analysis, not investment advice.")
    st.stop()

r, skipped = returns_for(trades, prices, horizon_days)
s = m.summary(r)
reasons = skipped["reason"].value_counts()
reason_text = "; ".join(f"{n} {why}" for why, n in reasons.items()) or "none skipped"

st.markdown(f"**Prices:** {source} · last price date **{last_price:%Y-%m-%d}** · "
            f"**{s['mentions']} of {len(trades)} mentions included** for {horizon_label.lower()} "
            f"(skipped: {reason_text}).")
if live and not source.startswith("live"):
    st.caption("Live download failed or was incomplete, so the snapshot is used instead.")

if s["mentions"] == 0:
    st.warning("None of the selected mentions have a full holding period yet. Try a shorter holding period.")
    st.info("Educational analysis, not investment advice.")
    st.stop()

# ---------- KPI cards ----------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Mentions included", f"{s['mentions']:,}")
c2.metric("Average return", pct(s["avg_return"]),
          delta=f"{pct(s['avg_excess'])} vs SPY", delta_color="normal")
c3.metric("Share that beat SPY", pct(s["hit_rate"], sign=False))
c4.metric("Total P&L ($1,000 each)", money(s["pnl"]))

if explain:
    beat_n = round(s["hit_rate"] * 10)
    st.success(
        f"**💡 The bottom line:** if you had put **$1,000 into every pick** and "
        + ("held them until today" if horizon_days is None else f"sold after {horizon_label.split(' (')[0]}")
        + f", the average pick made **{pct(s['avg_return'])}**, while simply "
        f"buying the S&P 500 fund on the same days made **{pct(s['avg_spy_return'])}**. About "
        f"**{beat_n} in 10** picks beat the market. "
        + ("In other words, following the TV picks did *worse* than doing nothing special."
           if s["avg_excess"] < 0 else "In other words, following the picks did *better* than the market."))

curve, port = curves_for(trades, prices)
sig = m.excess_significance(r)
risk = m.risk_metrics(port).set_index("strategy")

if explain:
    with st.expander("📖 What do these terms mean?"):
        st.markdown(
            "- **Return**: how much your money grew. +10% means $1,000 became $1,100.\n"
            "- **SPY / the market**: a fund that owns the 500 largest US companies. It's the simple "
            "\"do nothing\" alternative to picking stocks.\n"
            "- **Excess return / vs SPY**: the pick's return minus the market's return over the same days. "
            "Positive means the pick did better than just buying the market.\n"
            "- **Median**: the middle pick if you lined them all up from worst to best. A few huge winners "
            "can't pull it up the way they pull up the average.\n"
            "- **Is the gap real? (p-value)**: how likely a gap this big would be from pure luck. Below 0.05 "
            "(5%) is usually treated as \"probably not luck\".\n"
            "- **Sharpe ratio**: return earned for each unit of ups-and-downs. Higher means a smoother, "
            "better-rewarded ride.\n"
            "- **Max drawdown**: the worst drop from a high point before recovering: how painful the worst "
            "stretch would have felt.\n"
            "- **P&L**: profit and loss in dollars.")

st.markdown("##### Robustness and risk")
d1, d2, d3, d4 = st.columns(4)
d1.metric("Median return", pct(sig["median_return"]),
          delta=f"{pct(sig['median_excess'])} vs SPY", delta_color="normal",
          help="The middle mention. Unlike the average, a few huge winners can't pull it up.")
if pd.isna(sig["p_value"]):
    d2.metric("Is the gap vs SPY real?", "n/a", help="Needs at least 3 mentions.")
else:
    verdict = "Likely real" if sig["p_value"] < 0.05 else "Could be luck"
    d2.metric("Is the gap vs SPY real?", verdict,
              help="One-sample t-test of excess returns against zero. p below 0.05 means a gap this big "
                   "would rarely happen by chance. Picks made in the same weeks move together, so treat it as a rough guide.")
    d2.caption(f"p = {sig['p_value']:.3f} · t = {sig['t_stat']:.2f}")
if not risk.empty:
    pk, sp = risk.loc["Picks portfolio"], risk.loc["Same dollars in SPY"]
    d3.metric("Sharpe ratio (follow the picks)", f"{pk['sharpe']:.2f}",
              delta=f"{pk['sharpe'] - sp['sharpe']:+.2f} vs SPY ({sp['sharpe']:.2f})", delta_color="normal",
              help="Return per unit of risk (annualized, risk-free rate 0). Higher is better.")
    d4.metric("Max drawdown (follow the picks)", pct(pk["max_drawdown"], sign=False),
              help="Worst fall from a peak to a low. Smaller (closer to 0%) is better.")
    d4.caption(f"SPY: {pct(sp['max_drawdown'], sign=False)}")

# ---------- tabs ----------
tab1, tab2, tab3, tab4, tab5 = st.tabs(["Holding period", "Follow the picks", "Analysts", "Mentions",
                                        "🔎 Ticker lookup"])

with tab1:
    if curve.empty or curve["mentions"].iloc[0] == 0:
        st.warning("No selected mention has been held for 12 months yet, so the curve can't be drawn.")
    else:
        gap = curve["avg_excess"].iloc[-1]
        trend = "widens" if abs(gap) > abs(curve["avg_excess"].iloc[0]) else "narrows"
        lead = "beat" if gap > 0 else "trail"
        title = (f"Picks {lead} SPY by {abs(gap):.1%} after 12 months; "
                 f"the gap {trend} the longer you hold")
        long = curve.melt(id_vars="months", value_vars=["avg_return", "avg_spy_return"],
                          var_name="series", value_name="avg")
        long["series"] = long["series"].map({"avg_return": "Final Trades picks", "avg_spy_return": "SPY"})
        fig = px.line(long, x="months", y="avg", color="series", markers=True, title=title,
                      color_discrete_map={"Final Trades picks": BLUE, "SPY": GRAY},
                      labels={"months": "Months held", "avg": "Average return", "series": ""})
        fig.update_traces(line_width=2, marker_size=9,
                          hovertemplate="%{x} months: %{y:.1%}<extra>%{fullData.name}</extra>")
        fig.update_layout(yaxis_tickformat=".0%", xaxis_tickvals=curve["months"], hovermode="x unified")
        st.plotly_chart(fig, width="stretch")
        plain(
            f"This answers: *does waiting longer help?* Each dot is the average gain after holding a pick for 3, 6, "
            f"9 or 12 months. **Blue** is the recommended stocks, **gray** is the S&P 500 over the same days. "
            f"After 12 months the picks made **{pct(curve['avg_return'].iloc[-1])}** on average and the market made "
            f"**{pct(curve['avg_spy_return'].iloc[-1])}**. "
            + ("The gray line stays above the blue one, and the gap grows: holding the picks longer did not help them catch up."
               if gap < 0 and abs(gap) > abs(curve['avg_excess'].iloc[0]) else
               "The picks stay ahead of the market as you hold them longer." if gap > 0 else
               "The picks trail the market, though the gap shrinks the longer you hold."))
        show = curve.rename(columns={"months": "Months", "trading_days": "Trading days", "mentions": "Mentions",
                                     "avg_return": "Avg return", "avg_spy_return": "Avg SPY return",
                                     "avg_excess": "Avg excess", "hit_rate": "Beat SPY", "pnl": "Total P&L"})
        st.dataframe(show.style.format({"Avg return": "{:+.2%}", "Avg SPY return": "{:+.2%}",
                                        "Avg excess": "{:+.2%}", "Beat SPY": "{:.1%}", "Total P&L": money}),
                     hide_index=True, width="stretch")
        st.caption(f"Uses the same {int(curve['mentions'].iloc[0])} mentions at every point: only those "
                   "already held 12 months, so the curve shows the effect of holding longer, not a changing set of picks.")

with tab2:
    if port.empty:
        st.warning("No selected mention has a price on its entry day.")
    else:
        last = port.iloc[-1]
        inv, pv, sv = last["invested"], last["picks_value"], last["spy_value"]
        k1, k2, k3 = st.columns(3)
        k1.metric("Dollars invested", money(inv), help=f"{inv / m.STAKE:.0f} mentions × $1,000")
        k2.metric("Picks portfolio", money(pv), delta=pct(pv / inv - 1))
        k3.metric("Same dollars in SPY", money(sv), delta=pct(sv / inv - 1))
        diff = pv - sv
        title = (f"Following every pick left you {money(abs(diff))} "
                 f"{'ahead of' if diff > 0 else 'behind'} simply buying SPY")
        fig = go.Figure()
        fig.add_scatter(x=port["date"], y=port["picks_value"], name="Picks portfolio", line=dict(color=BLUE, width=2))
        fig.add_scatter(x=port["date"], y=port["spy_value"], name="Same dollars in SPY", line=dict(color=GRAY, width=2))
        fig.add_scatter(x=port["date"], y=port["invested"], name="Dollars invested",
                        line=dict(color="#c9ced6", width=2, dash="dot"))
        fig.update_traces(hovertemplate="%{x|%b %d, %Y}: $%{y:,.0f}<extra>%{fullData.name}</extra>")
        fig.update_layout(title=title, yaxis_tickprefix="$", yaxis_tickformat=",.0f",
                          hovermode="x unified", legend_title_text="", xaxis_title=None, yaxis_title="Value")
        st.plotly_chart(fig, width="stretch")
        plain(
            f"Imagine you bought **$1,000 of every stock** the moment it was recommended, and never sold. "
            f"The **dotted line** is how much money you'd have put in so far (it climbs as new picks arrive). "
            f"The **blue line** is what those stocks are worth; the **gray line** is what the same money would be "
            f"worth if you had bought the S&P 500 fund instead. Today you'd have put in **{money(inv)}**: "
            f"the picks are worth **{money(pv)}** and the market fund **{money(sv)}**. "
            + ("Following the picks came out ahead." if pv > sv else
               "Simply buying the market would have left you better off, with less work."))
        st.caption("$1,000 into every mention at its entry close, never sold. Companies that stop trading "
                   "(acquired or delisted) are carried at their last price.")
        if not risk.empty:
            st.markdown("**Risk-adjusted comparison** (time-weighted, so new money added each day doesn't count as gains)")
            rt = risk.reset_index().rename(columns={"strategy": "Strategy", "total_return": "Time-weighted return",
                                                    "ann_volatility": "Volatility (annual)", "sharpe": "Sharpe ratio",
                                                    "max_drawdown": "Max drawdown"})
            st.dataframe(rt.style.format({"Time-weighted return": "{:+.1%}", "Volatility (annual)": "{:.1%}",
                                          "Sharpe ratio": "{:.2f}", "Max drawdown": "{:.1%}"}),
                         hide_index=True, width="stretch")

with tab3:
    min_n = st.slider("Minimum number of mentions per analyst", 1, 30, 5)
    by = (r.groupby("guest")
           .agg(mentions=("mention_id", "count"), avg_return=("return", "mean"),
                avg_excess=("excess", "mean"), hit_rate=("beat_spy", "mean"), pnl=("pnl", "sum"))
           .reset_index())
    by = by[by["mentions"] >= min_n].sort_values("avg_excess")
    if by.empty:
        st.warning("No analyst has that many mentions in this holding period. Lower the slider.")
    else:
        n_beat = int((by["avg_excess"] > 0).sum())
        title = f"{n_beat} of {len(by)} analysts beat SPY on average over {horizon_label.lower()}"
        by["result"] = by["avg_excess"].apply(lambda x: "Beat SPY" if x > 0 else "Trailed SPY")
        fig = px.bar(by, x="avg_excess", y="guest", orientation="h", color="result", title=title,
                     color_discrete_map={"Beat SPY": BLUE, "Trailed SPY": ORANGE},
                     custom_data=["mentions"],
                     labels={"avg_excess": "Average excess return vs SPY", "guest": "", "result": ""})
        fig.update_traces(hovertemplate="%{y}: %{x:+.1%} vs SPY (%{customdata[0]} mentions)<extra></extra>")
        fig.update_layout(xaxis_tickformat="+.0%", height=max(300, 28 * len(by) + 120),
                          yaxis={"categoryorder": "array", "categoryarray": by["guest"].tolist()})
        st.plotly_chart(fig, width="stretch")
        best, worst = by.iloc[-1], by.iloc[0]
        plain(
            f"Each bar is one analyst. It shows how much better (**blue, to the right**) or worse (**orange, to the "
            f"left**) their picks did than the market, on average. **{best['guest']}** was best "
            f"({pct(best['avg_excess'])} vs the market over {int(best['mentions'])} picks) and "
            f"**{worst['guest']}** was worst ({pct(worst['avg_excess'])} over {int(worst['mentions'])} picks). "
            f"Be careful with analysts who have only a few picks: a couple of lucky calls can put someone at the top. "
            f"That's what the slider is for.")
        table = by.drop(columns="result").sort_values("avg_excess", ascending=False).rename(columns={
            "guest": "Analyst", "mentions": "Mentions", "avg_return": "Avg return",
            "avg_excess": "Avg excess", "hit_rate": "Beat SPY", "pnl": "Total P&L"})
        st.dataframe(table.style.format({"Avg return": "{:+.2%}", "Avg excess": "{:+.2%}",
                                         "Beat SPY": "{:.1%}", "Total P&L": money}),
                     hide_index=True, width="stretch")

with tab4:
    share_neg = (r["excess"] < 0).mean()
    title = f"{share_neg:.0%} of mentions trailed SPY over {horizon_label.lower()}"
    fig = px.histogram(r, x="excess", nbins=50, title=title, color_discrete_sequence=[BLUE],
                       labels={"excess": "Excess return vs SPY"})
    fig.add_vline(x=0, line_width=2, line_dash="dash", line_color="#c9ced6")
    fig.update_traces(marker_line_color="#0B1F3A", marker_line_width=1,
                      hovertemplate="%{x}: %{y} mentions<extra></extra>")
    fig.update_layout(xaxis_tickformat="+.0%", yaxis_title="Mentions", bargap=0.02)
    st.plotly_chart(fig, width="stretch")
    plain(
        f"Each bar counts how many picks landed in a range of results **compared with the market**. "
        f"The **dashed line is zero**: bars to the right beat the market, bars to the left fell short. "
        f"Here **{(r['excess'] > 0).sum()} of {len(r)}** picks ({(r['excess'] > 0).mean():.0%}) are to the right. "
        f"The long tail on the right is a handful of big winners; they are why the *average* pick looks "
        f"better than the *typical* one.")

    cols = ["episode_date", "guest", "ticker", "company", "entry_date", "exit_date",
            "return", "spy_return", "excess", "pnl"]
    fmt = {"return": "{:+.1%}", "spy_return": "{:+.1%}", "excess": "{:+.1%}", "pnl": money,
           "episode_date": "{:%Y-%m-%d}", "entry_date": "{:%Y-%m-%d}", "exit_date": "{:%Y-%m-%d}"}
    b, w = st.columns(2)
    with b:
        st.subheader("Best 10 (excess vs SPY)")
        st.dataframe(r.nlargest(10, "excess")[cols].style.format(fmt), hide_index=True, width="stretch")
    with w:
        st.subheader("Worst 10 (excess vs SPY)")
        st.dataframe(r.nsmallest(10, "excess")[cols].style.format(fmt), hide_index=True, width="stretch")

    with st.expander("All mentions"):
        all_rows = r.sort_values("episode_date")
        st.dataframe(all_rows[cols].style.format(fmt), hide_index=True, width="stretch")
        st.download_button("Download as CSV", all_rows.to_csv(index=False).encode("utf-8"),
                           file_name=f"final_trades_{horizon_days or 'latest'}d.csv", mime="text/csv")

with tab5:
    picked = trades["ticker"].value_counts()
    options = sorted(picked.index)
    default = options.index(picked.index[0])
    names = trades.drop_duplicates("ticker").set_index("ticker")["company"]
    tk = st.selectbox("Search a ticker or company", options, index=default,
                      format_func=lambda t: f"{t} · {names[t]} ({picked[t]} mentions)")
    hist = prices[prices["ticker"].isin([tk, m.BENCH])].pivot_table(index="date", columns="ticker", values="close")
    mine = trades[trades["ticker"] == tk].sort_values("episode_date")
    res = r[r["ticker"] == tk].set_index("mention_id")

    if tk not in hist.columns:
        st.warning(f"No prices for {tk} in the data (it may have been acquired or delisted).")
    else:
        hist = hist.dropna(subset=[tk])
        first, latest = hist[tk].iloc[0], hist[tk].iloc[-1]
        n_res = len(res)
        k1, k2, k3 = st.columns(3)
        k1.metric("Times picked", f"{len(mine)}", help=f"By {mine['guest'].nunique()} analyst(s)")
        if n_res:
            k2.metric(f"Avg return ({horizon_label.split(' (')[0]})", pct(res["return"].mean()),
                      delta=f"{pct(res['excess'].mean())} vs SPY", delta_color="normal")
            k3.metric("Picks that beat SPY", f"{int(res['beat_spy'].sum())} of {n_res}")
        else:
            k2.metric(f"Avg return ({horizon_label.split(' (')[0]})", "n/a")
            k3.metric("Picks that beat SPY", "n/a")

        spy_scaled = hist[m.BENCH] / hist[m.BENCH].iloc[0] * first
        up = latest / first - 1
        fig = go.Figure()
        fig.add_scatter(x=hist.index, y=hist[tk], name=tk, line=dict(color=BLUE, width=2),
                        hovertemplate="%{x|%b %d, %Y}: $%{y:,.2f}<extra>" + tk + "</extra>")
        fig.add_scatter(x=hist.index, y=spy_scaled, name="SPY (scaled to same start)",
                        line=dict(color=GRAY, width=2, dash="dot"),
                        hovertemplate="%{x|%b %d, %Y}: $%{y:,.2f}<extra>SPY scaled</extra>")
        entry_px = hist[tk].reindex(hist.index)
        pos = hist.index.searchsorted(mine["episode_date"].values)
        ok = pos < len(hist)
        mk = mine[ok].copy()
        mk["entry_date"] = hist.index[pos[ok]]
        mk["px"] = entry_px.iloc[pos[ok]].values
        mk["beat"] = mk["mention_id"].map(res["beat_spy"])
        mk["label"] = mk["beat"].map({True: "Pick beat SPY", False: "Pick trailed SPY"}).fillna("Not scored yet")
        for lab, col in [("Pick beat SPY", BLUE), ("Pick trailed SPY", ORANGE), ("Not scored yet", GRAY)]:
            sub = mk[mk["label"] == lab]
            if len(sub):
                fig.add_scatter(x=sub["entry_date"], y=sub["px"], mode="markers", name=lab,
                                marker=dict(color=col, size=11, line=dict(color="#0B1F3A", width=2)),
                                customdata=sub[["guest"]], hovertemplate="%{x|%b %d, %Y}: picked by "
                                "%{customdata[0]} at $%{y:,.2f}<extra></extra>")
        fig.update_layout(title=f"{tk} is {'up' if up >= 0 else 'down'} {abs(up):.0%} since the start of 2025 "
                                f"vs SPY {spy_scaled.iloc[-1] / first - 1:+.0%}",
                          yaxis_tickprefix="$", hovermode="closest", legend_title_text="",
                          xaxis_title=None, yaxis_title="Price (adjusted)")
        st.plotly_chart(fig, width="stretch")
        plain(
            f"The **blue line** is {tk}'s share price; the **dotted gray line** shows what the same money in the "
            f"S&P 500 (SPY) would have done. Each **dot** is a day an analyst recommended {tk} on TV. "
            + (f"Of the {n_res} recommendations we can score, **{int(res['beat_spy'].sum())}** did better than "
               f"simply owning the market ({horizon_label.split(' (')[0].lower()}), and on average they made "
               f"**{pct(res['return'].mean())}** vs **{pct(res['spy_return'].mean())}** for the market. "
               if n_res else "None of these recommendations has been held long enough to score yet. ")
            + ("Orange dots near the top of the line mean the stock was recommended after it had already gone up."
               if n_res and res['beat_spy'].mean() < 0.5 else ""))
        st.caption(f"Each dot is a Final Trade mention, colored by whether it beat SPY over {horizon_label.lower()}.")

        tbl = mine[["mention_id", "episode_date", "guest"]].merge(
            res[["entry_date", "exit_date", "return", "spy_return", "excess", "pnl"]],
            left_on="mention_id", right_index=True, how="left").drop(columns="mention_id")
        tbl.columns = ["Episode", "Analyst", "Bought", "Sold", "Return", "SPY return", "Excess", "P&L"]
        st.dataframe(tbl.style.format({"Return": "{:+.1%}", "SPY return": "{:+.1%}", "Excess": "{:+.1%}",
                                       "P&L": lambda v: "not scored" if pd.isna(v) else money(v),
                                       "Episode": "{:%Y-%m-%d}", "Bought": "{:%Y-%m-%d}",
                                       "Sold": "{:%Y-%m-%d}"}, na_rep="—"),
                     hide_index=True, width="stretch")

st.info("Educational analysis, not investment advice.")
