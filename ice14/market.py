"""Final Trades data layer (MIS3060 Week 14).

2025 CNBC Halftime Report "Final Trades" picks + daily prices -> long-term returns on $1,000 per
mention vs SPY, a holding-period curve, and a "follow the picks" portfolio over time.
"""
from pathlib import Path
import os
import pandas as pd

DATA_DIR = Path(os.environ.get("FT_DATA_DIR", Path(__file__).parent / "data"))
TRADES_FILE = "final_trades_2025.csv"     # instructor-provided: episode_date, guest, ticker, company
SNAPSHOT_FILE = "prices_snapshot.csv"     # built by build_market_snapshot.py: date, ticker, close
BENCH = "SPY"
STAKE = 1_000.0
PRICE_START = "2024-12-31"                # prices are needed from just before the first 2025 episode

# Holding periods in trading days (about 21 trading days per month)
HORIZONS = {
    "3 months (63 trading days)": 63,
    "6 months (126 trading days)": 126,
    "12 months (252 trading days)": 252,
    "To latest close": None,
}
CURVE_DAYS = (63, 126, 189, 252)          # 3, 6, 9 and 12 months


def load_trades(data_dir: Path = DATA_DIR) -> pd.DataFrame:
    t = pd.read_csv(Path(data_dir) / TRADES_FILE, parse_dates=["episode_date"])
    t["ticker"] = t["ticker"].str.strip().str.upper()
    t["mention_id"] = range(1, len(t) + 1)
    return t


def load_snapshot(data_dir: Path = DATA_DIR) -> pd.DataFrame:
    p = pd.read_csv(Path(data_dir) / SNAPSHOT_FILE, parse_dates=["date"])
    return p[["date", "ticker", "close"]]


def download_prices(tickers, start, end) -> pd.DataFrame:
    """Live adjusted closes from Yahoo Finance via yfinance, in long format. Raises on failure."""
    import logging
    import yfinance as yf
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)      # silence per-ticker error spam
    tickers = sorted(set(tickers))
    raw = yf.download(tickers, start=start, end=end, auto_adjust=True, progress=False)
    close = raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw[["Close"]].rename(columns={"Close": tickers[0]})
    long = close.reset_index().melt(id_vars="Date", var_name="ticker", value_name="close").dropna()
    long = long.rename(columns={"Date": "date"})
    if long.empty:
        raise RuntimeError("yfinance returned no data")
    return long


def get_prices(tickers, start, end, live: bool = False, data_dir: Path = DATA_DIR):
    """Try live data if asked; fall back to the committed snapshot. Returns (prices, source).
    Live is used only if every ticker that is in the snapshot also came back live."""
    snap = load_snapshot(data_dir)
    snap = snap[snap["ticker"].isin(set(tickers))]
    if live:
        try:
            live_prices = download_prices(tickers, start, end)
            if set(snap["ticker"]) <= set(live_prices["ticker"]):
                return live_prices, "live (Yahoo Finance)"
        except Exception:
            pass
    return snap, "snapshot CSV"


def price_table(prices: pd.DataFrame) -> pd.DataFrame:
    """Prices pivoted wide: one row per trading day, one column per ticker."""
    return prices.pivot_table(index="date", columns="ticker", values="close").sort_index()


def _entry_positions(trades: pd.DataFrame, dates: pd.DatetimeIndex):
    """Row number of each mention's entry day: the first trading day on or after the episode date.
    searchsorted finds where the episode date would slot into the sorted list of trading days."""
    return dates.searchsorted(trades["episode_date"].values, side="left")


def mention_returns(trades: pd.DataFrame, prices: pd.DataFrame, horizon_days) -> pd.DataFrame:
    """One row per mention with mention_id, episode_date, guest, ticker,
    company, entry_date, exit_date, trading_days, return, spy_return, excess, pnl ($1,000 stake) and beat_spy.
    Entry = close on the episode date or the next trading day; exit = horizon_days trading days later,
    or the latest close when horizon_days is None. SPY over the same two dates is the benchmark.
    Skip mentions whose holding period has not been reached yet or whose prices are missing."""
    cols = ["mention_id", "episode_date", "guest", "ticker", "company", "entry_date", "exit_date",
            "trading_days", "return", "spy_return", "excess", "pnl", "beat_spy"]
    wide = price_table(prices)
    dates = wide.index                      # every trading day = one row
    last = len(dates) - 1
    entry_pos = _entry_positions(trades, dates)

    rows = []
    for (_, m), i in zip(trades.iterrows(), entry_pos):
        if i > last:                                       # episode after the last price date
            continue
        j = last if horizon_days is None else i + int(horizon_days)
        if j > last:                                       # selling date not reached yet
            continue
        if m["ticker"] not in wide.columns or BENCH not in wide.columns:
            continue
        p_in, p_out = wide[m["ticker"]].iloc[i], wide[m["ticker"]].iloc[j]
        s_in, s_out = wide[BENCH].iloc[i], wide[BENCH].iloc[j]
        if pd.isna(p_in) or pd.isna(p_out) or pd.isna(s_in) or pd.isna(s_out):
            continue                                       # missing price (e.g. acquired / delisted)
        ret, spy = p_out / p_in - 1, s_out / s_in - 1
        rows.append({
            "mention_id": m["mention_id"], "episode_date": m["episode_date"], "guest": m["guest"],
            "ticker": m["ticker"], "company": m["company"],
            "entry_date": dates[i], "exit_date": dates[j], "trading_days": j - i,
            "return": ret, "spy_return": spy, "excess": ret - spy,
            "pnl": STAKE * ret, "beat_spy": bool(ret > spy),
        })
    return pd.DataFrame(rows, columns=cols)


def skipped_mentions(trades: pd.DataFrame, prices: pd.DataFrame, horizon_days) -> pd.DataFrame:
    """Helper for the app: the mentions mention_returns() leaves out, with a plain-English reason."""
    kept = set(mention_returns(trades, prices, horizon_days)["mention_id"])
    wide = price_table(prices)
    last = len(wide.index) - 1
    out = trades[~trades["mention_id"].isin(kept)].copy()
    pos = _entry_positions(out, wide.index)
    too_recent = [i > last or (horizon_days is not None and i + int(horizon_days) > last) for i in pos]
    out["reason"] = ["holding period not reached yet" if r else "price missing (no data, acquired or delisted)"
                     for r in too_recent]
    return out


def summary(r: pd.DataFrame) -> dict:
    """Dictionary with mentions, avg_return, avg_spy_return, avg_excess,
    hit_rate (share that beat SPY) and pnl (sum). Handle an empty table."""
    if r is None or len(r) == 0:
        return {"mentions": 0, "avg_return": float("nan"), "avg_spy_return": float("nan"),
                "avg_excess": float("nan"), "hit_rate": float("nan"), "pnl": 0.0}
    return {
        "mentions": int(len(r)),
        "avg_return": float(r["return"].mean()),
        "avg_spy_return": float(r["spy_return"].mean()),
        "avg_excess": float(r["excess"].mean()),
        "hit_rate": float(r["beat_spy"].mean()),
        "pnl": float(r["pnl"].sum()),
    }


def holding_curve(trades: pd.DataFrame, prices: pd.DataFrame, days=CURVE_DAYS) -> pd.DataFrame:
    """Average return, SPY return, excess and hit rate after each holding period in
    `days` (3, 6, 9, 12 months), using the SAME mentions at every point: only those that have reached the
    longest period. One row per period with months, trading_days and the summary() values."""
    days = sorted(days)
    keep = set(mention_returns(trades, prices, days[-1])["mention_id"])   # mentions that made it to the end
    same = trades[trades["mention_id"].isin(keep)]
    rows = []
    for d in days:
        s = summary(mention_returns(same, prices, d))
        rows.append({"months": round(d / 21), "trading_days": d, **s})
    return pd.DataFrame(rows)


def portfolio_curve(trades: pd.DataFrame, prices: pd.DataFrame) -> pd.DataFrame:
    """'Follow the picks'. $1,000 invested in every mention at its entry close and never
    sold, vs the same dollars put into SPY on the same dates. One row per trading day from the first
    entry: date, invested, picks_value, spy_value. An entry needs a real price that day; a ticker that
    stops trading later is carried at its last price."""
    cols = ["date", "invested", "picks_value", "spy_value"]
    wide = price_table(prices)
    dates = wide.index
    filled = wide.ffill()                    # a ticker that stops trading keeps its last price
    entry_pos = _entry_positions(trades, dates)

    invested = pd.Series(0.0, index=dates)
    picks = pd.Series(0.0, index=dates)
    spy = pd.Series(0.0, index=dates)
    for (_, m), i in zip(trades.iterrows(), entry_pos):
        if i >= len(dates) or m["ticker"] not in wide.columns:
            continue
        p_in, s_in = wide[m["ticker"]].iloc[i], wide[BENCH].iloc[i]
        if pd.isna(p_in) or pd.isna(s_in):  # needs a real price on the entry day
            continue
        held = dates >= dates[i]
        invested[held] += STAKE
        picks[held] += STAKE / p_in * filled[m["ticker"]][held]
        spy[held] += STAKE / s_in * filled[BENCH][held]

    out = pd.DataFrame({"date": dates, "invested": invested.values,
                        "picks_value": picks.values, "spy_value": spy.values})
    out = out[out["invested"] > 0].reset_index(drop=True)
    return out[cols]


# ---------- extra metrics (added after ICE 14 for the improved app) ----------
def risk_metrics(port: pd.DataFrame) -> pd.DataFrame:
    """Risk-adjusted view of the follow-the-picks portfolio vs SPY, from portfolio_curve().
    New money arrives on most days, so a day's return strips out that day's new $1,000s first:
    day return = (value today - new money today) / value yesterday - 1  (a time-weighted return).
    Returns one row per strategy with total_return, ann_volatility, sharpe (risk-free rate 0) and max_drawdown."""
    cols = ["strategy", "total_return", "ann_volatility", "sharpe", "max_drawdown"]
    if port is None or len(port) < 3:
        return pd.DataFrame(columns=cols)
    new_money = port["invested"].diff().fillna(0)
    rows = []
    for name, col in [("Picks portfolio", "picks_value"), ("Same dollars in SPY", "spy_value")]:
        daily = ((port[col] - new_money) / port[col].shift(1) - 1).iloc[1:]
        growth = (1 + daily).cumprod()                       # value of $1 invested at the start
        drawdown = growth / growth.cummax() - 1
        vol = daily.std() * 252 ** 0.5
        rows.append({
            "strategy": name,
            "total_return": float(growth.iloc[-1] - 1),
            "ann_volatility": float(vol),
            "sharpe": float(daily.mean() * 252 / vol) if vol > 0 else float("nan"),
            "max_drawdown": float(drawdown.min()),
        })
    return pd.DataFrame(rows, columns=cols)


def excess_significance(r: pd.DataFrame) -> dict:
    """Is the average excess return different from zero, or could it be luck?
    One-sample t-test on the excess column (normal approximation for the p-value; fine with 100+ mentions).
    Also returns the median return and median excess, which are not pulled around by a few huge winners."""
    import math
    out = {"mentions": int(len(r)), "median_return": float("nan"), "median_excess": float("nan"),
           "t_stat": float("nan"), "p_value": float("nan")}
    if r is None or len(r) == 0:
        return out
    x = r["excess"].astype(float)
    out["median_return"] = float(r["return"].median())
    out["median_excess"] = float(x.median())
    if len(x) > 2 and x.std() > 0:
        t = x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))
        out["t_stat"] = float(t)
        out["p_value"] = float(math.erfc(abs(t) / math.sqrt(2)))   # two-sided
    return out
