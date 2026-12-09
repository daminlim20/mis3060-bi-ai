"""Wildcat Capital KPI functions — the same definitions as the Assignment 6 DAX measures.

Rules: AUM is a balance (last month in the selection, never summed across months);
fees and flows are summed; rates are recomputed from sums, never averaged;
net flows = Deposits - Withdrawals only. No Streamlit code in this file.
Every function takes the monthly table from wildcat.data.build_monthly() (already filtered).
"""
import math

import numpy as np
import pandas as pd

ALPHA_HIGH = 0.02   # >= +2.00 pts AUM-weighted alpha -> "Outperforming"
ALPHA_LOW = -0.02   # <= -2.00 pts -> "Lagging"; anything between -> "In line"
FEE_GAP_FLAG_BPS = 3.0  # advisor fee yield 3+ bps away from the firm is flagged (2024 spread: -3.5 to +8.1)


def _div(num, den):
    """num / den, or NaN when the denominator is zero or missing (like DAX DIVIDE)."""
    if den is None or pd.isna(den) or den == 0:
        return np.nan
    return num / den


def _last(df: pd.DataFrame) -> pd.DataFrame:
    """Rows of the last month (max period) in the selection."""
    if df.empty:
        return df
    return df[df["period"] == df["period"].max()]


def ending_aum(df: pd.DataFrame) -> float:
    """Ending AUM = sum of AUM in the last month of the selection (a balance, never summed across months)."""
    if df.empty:
        return np.nan
    return float(_last(df)["aum"].sum())


def ending_clients(df: pd.DataFrame) -> int:
    """Ending Clients = number of clients with a snapshot in the last month of the selection."""
    if df.empty:
        return 0
    return int(_last(df)["clients"].sum())


def total_fees(df: pd.DataFrame) -> float:
    """Total Fees = sum of fee amounts over every month in the selection (a flow)."""
    return float(df["fees"].sum())


def net_flows(df: pd.DataFrame) -> float:
    """Net Flows = sum of Deposits - sum of Withdrawals in the selection (dividends, buys, sells, fees excluded)."""
    return float(df["deposits"].sum() - df["withdrawals"].sum())


def effective_fee_rate_bps(df: pd.DataFrame) -> float:
    """Effective Fee Rate (bps) = Total Fees x 12 x 10,000 / sum of fee basis (aum_basis), as in ICE 13."""
    return _div(total_fees(df) * 12 * 10_000, df["fee_basis"].sum())


def fee_yield_bps(df: pd.DataFrame) -> float:
    """Fee Yield (bps) = Total Fees x 12 x 10,000 / sum of monthly AUM (annualised fees over average AUM)."""
    return _div(total_fees(df) * 12 * 10_000, df["aum"].sum())


def weighted_alpha(df: pd.DataFrame) -> float:
    """AUM-Weighted Alpha = alpha_num / alpha_den at the last month; suspect returns are excluded."""
    last = _last(df)
    if last.empty:
        return np.nan
    return _div(last["alpha_num"].sum(), last["alpha_den"].sum())


def client_alpha(rows: pd.DataFrame) -> float:
    """AUM-weighted alpha of client snapshot rows: sum(aum x alpha) / sum(aum), suspect and missing returns excluded."""
    ok = rows[(rows["is_return_suspect"] == 0) & rows["active_alpha_ytd"].notna()]
    return _div((ok["aum"] * ok["active_alpha_ytd"]).sum(), ok["aum"].sum())


def alpha_signal(alpha: float) -> str:
    """Alpha Signal: 'Outperforming' if alpha >= +2%, 'Lagging' if <= -2%, else 'In line'; 'n/a' if missing."""
    if alpha is None or pd.isna(alpha):
        return "n/a"
    if alpha >= ALPHA_HIGH:
        return "Outperforming"
    if alpha <= ALPHA_LOW:
        return "Lagging"
    return "In line"


def growth_split(df: pd.DataFrame, year: int) -> dict:
    """Ending AUM, Ending AUM LY, AUM YoY %, Net Flows, Market Change = (End - End LY) - Net Flows, Organic Growth = Net Flows / End LY."""
    cur = df[df["year"] == year]
    ly = df[df["year"] == year - 1]
    end = ending_aum(cur)
    end_ly = ending_aum(ly)  # NaN when there is no prior year (first year = 2020)
    flows = net_flows(cur)
    has_ly = not pd.isna(end_ly)
    return {
        "ending_aum": end,
        "ending_aum_ly": end_ly,
        "aum_change": end - end_ly if has_ly else np.nan,
        "aum_yoy": _div(end - end_ly, end_ly) if has_ly else np.nan,
        "net_flows": flows,
        "market_change": (end - end_ly) - flows if has_ly else np.nan,
        "organic_growth": _div(flows, end_ly) if has_ly else np.nan,
    }


def growth_headline(gs: dict, year: int) -> str:
    """Insight title from growth_split: who drove the year's AUM change (markets or new money)."""
    chg, mkt, nf = gs["aum_change"], gs["market_change"], gs["net_flows"]
    if pd.isna(chg):
        return f"{year} is the first year of data: no prior year to compare, so growth cannot be split"
    if chg == 0:
        return f"AUM was unchanged in {year}: net flows {money(nf)} offset market change {money(mkt)}"
    if chg > 0:
        share = _div(mkt, chg)
        if not pd.isna(share) and share >= 0.5:
            return (f"Markets drove {share:.0%} of {year} AUM growth; "
                    f"new money added only {money(nf)}")
        return f"New money drove {1 - share:.0%} of {year} AUM growth ({money(nf)} net flows)"
    return (f"AUM fell {money(-chg)} in {year}: markets {money(mkt)}, new money {money(nf)}")


def split_by(df: pd.DataFrame, year: int, col: str) -> pd.DataFrame:
    """growth_split for each value of col (e.g. client_tier, region), sorted by AUM change descending."""
    rows = [{col: k, **growth_split(g, year)} for k, g in df.groupby(col)]
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    # share of growth from new money; only meaningful when the segment grew (avoids inf / sign flips)
    out["flow_share"] = (out["net_flows"] / out["aum_change"]).where(out["aum_change"] > 0)
    return out.sort_values("aum_change", ascending=False).reset_index(drop=True)


def fee_flag(gap_bps: float) -> str:
    """Flag: 'Below firm' if gap <= -3 bps, 'Above firm' if gap >= +3 bps, else 'In line'; 'n/a' if missing."""
    if gap_bps is None or pd.isna(gap_bps):
        return "n/a"
    if gap_bps <= -FEE_GAP_FLAG_BPS:
        return "Below firm"
    if gap_bps >= FEE_GAP_FLAG_BPS:
        return "Above firm"
    return "In line"


def split_headline(split: pd.DataFrame, col: str) -> str:
    """Insight title for a tier/region split; worded for growth or for a decline (e.g. 2022)."""
    if split.empty:
        return ""
    total = split["aum_change"].sum()
    if pd.isna(total):
        return ""
    if total > 0:
        top = split.iloc[0]
        grew = split[split["flow_share"].notna()]
        tail = ""
        if not grew.empty:
            best = grew.loc[grew["flow_share"].idxmax()]
            noun = {"client_tier": "tier", "region": "region"}.get(col, "segment")
            if best["flow_share"] < 0.10:   # new money small everywhere: say so
                tail = f"; new money ≤ {best['flow_share']:.0%} of growth in every {noun}"
            else:
                tail = f"; new money is the biggest share for {best[col]} ({best['flow_share']:.0%})"
        return f"{top[col]} added the most ({money(top['aum_change'])}, {top['aum_change'] / total:.0%} of growth){tail}"
    worst = split.loc[split["aum_change"].idxmin()]
    return (f"{worst[col]} lost the most ({money(worst['aum_change'])}); "
            f"market change of {money(split['market_change'].sum())} drove the decline")


def advisor_scorecard(df: pd.DataFrame, year: int) -> pd.DataFrame:
    """One row per advisor: Ending AUM, AUM YoY, clients, fee yield, gap vs. firm (bps), alpha and a flag.

    Gap vs. firm = advisor fee yield - fee yield of the same filtered data (same tiers, regions, year),
    so a tier filter compares like with like and the flag reflects pricing, not client mix.
    """
    cur = df[df["year"] == year]
    firm_rate = fee_yield_bps(cur)
    rows = []
    for (aid, name, region), g in df.groupby(["advisor_id", "advisor_name", "region"]):
        gs = growth_split(g, year)
        gc = g[g["year"] == year]
        rate = fee_yield_bps(gc)
        alpha = weighted_alpha(gc)
        gap = rate - firm_rate
        rows.append({
            "advisor_id": aid,
            "advisor": name,
            "region": region,
            "ending_aum": gs["ending_aum"],
            "aum_yoy": gs["aum_yoy"],
            "clients": ending_clients(gc),
            "fee_yield_bps": rate,
            "gap_vs_firm_bps": gap,
            "alpha": alpha,
            "flag": fee_flag(gap),
        })
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    return out[out["clients"] > 0].sort_values("ending_aum", ascending=False).reset_index(drop=True)


def money(x) -> str:
    """Format dollars as $1.23B / $45.6M / $7.8K with the sign first (-$1.2M); NaN or None -> 'n/a'."""
    if x is None or (isinstance(x, float) and math.isnan(x)) or pd.isna(x):
        return "n/a"
    sign = "-" if x < 0 else ""
    a = abs(float(x))
    if a >= 1e9:
        return f"{sign}${a / 1e9:,.2f}B"
    if a >= 1e6:
        return f"{sign}${a / 1e6:,.1f}M"
    if a >= 1e3:
        return f"{sign}${a / 1e3:,.1f}K"
    return f"{sign}${a:,.0f}"


def pct(x, digits: int = 1) -> str:
    """Format a ratio as a percentage with the sign kept (0.0073 -> '0.7%'); NaN -> 'n/a'."""
    if x is None or pd.isna(x):
        return "n/a"
    return f"{x * 100:.{digits}f}%"


def bps(x, digits: int = 1) -> str:
    """Format basis points ('43.2 bps'); NaN -> 'n/a'."""
    if x is None or pd.isna(x):
        return "n/a"
    return f"{x:.{digits}f} bps"
