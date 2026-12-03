"""HW7 Part D - reconcile the dashboard's 2024 KPIs to independent pandas calculations.
Extends hw06/scripts/01_reconcile_measures.py (same measure logic and tolerances).

Usage (from hw07/):
    python scripts/01_reconcile_kpis.py --data "<folder with the clean Wildcat CSVs>"

Reads:  <data>/fact_portfolio_snapshot.csv, fact_fees.csv, fact_transactions.csv, dim_client.csv, dim_advisor.csv
        reports/powerbi_values.csv   (measure, slice, value) read from Power BI cards / tables
        data/growth_extract.csv      (for the extract check)
Writes: reports/kpi_reconciliation.csv (measure, slice, powerbi_value, pandas_value, abs_diff, match)
        reports/extract_check.csv
Fix carried over from the HW6 Claude Code review: OUTER join, so a value missing on either side is a failure.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
YEAR, LY = 2024, 2023
P2_TIER = "UHNW"  # Page 2 tier reconciled

CURRENCY = {"Ending AUM", "Ending AUM LY", "Net Flows", "Market Change", "Avg AUM per Client", "Total Fees"}
COUNT = {"Ending Clients"}
TEXT = {"Alpha Signal"}


def tolerance(m):
    if m in CURRENCY or m == "Fee Yield (bps)":
        return 0.01
    if m in COUNT:
        return 0.0
    return 0.0001  # ratios, %


def load(d):
    d = Path(d)
    snap = pd.read_csv(d / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"])
    fees = pd.read_csv(d / "fact_fees.csv", parse_dates=["fee_date"])
    txn = pd.read_csv(d / "fact_transactions.csv", parse_dates=["txn_date"])
    cl = pd.read_csv(d / "dim_client.csv")[["client_id", "client_tier"]]
    adv = pd.read_csv(d / "dim_advisor.csv")[["advisor_id", "region"]]
    out = []
    for df, dcol in ((snap, "snapshot_date"), (fees, "fee_date"), (txn, "txn_date")):
        n = len(df)
        df = df.merge(cl, on="client_id", how="left").merge(adv, on="advisor_id", how="left")  # fact advisor_id = active relationship
        assert len(df) == n
        df["yr"] = df[dcol].dt.year
        out.append(df)
    return out


def last(s):
    return s[s.snapshot_date == s.snapshot_date.max()] if len(s) else s


def measures(snap, fees, txn, tier=None, region=None):
    def f(df, yr):
        m = df.yr == yr
        if tier is not None:
            m &= df.client_tier == tier
        if region is not None:
            m &= df.region == region
        return df[m]
    s, s_ly, fe, t = f(snap, YEAR), f(snap, LY), f(fees, YEAR), f(txn, YEAR)
    o = {}
    o["Ending AUM"] = last(s).aum.sum()
    o["Ending AUM LY"] = last(s_ly).aum.sum()
    o["AUM YoY %"] = (o["Ending AUM"] - o["Ending AUM LY"]) / o["Ending AUM LY"]
    o["Net Flows"] = t.loc[t.txn_type == "Deposit", "amount"].sum() - t.loc[t.txn_type == "Withdrawal", "amount"].sum()
    o["Market Change"] = o["Ending AUM"] - o["Ending AUM LY"] - o["Net Flows"]
    o["Organic Growth Rate"] = o["Net Flows"] / o["Ending AUM LY"]
    o["Ending Clients"] = float(last(s).client_id.nunique())
    o["Avg AUM per Client"] = o["Ending AUM"] / o["Ending Clients"]
    o["Total Fees"] = fe.amount.sum()
    o["Fee Yield (bps)"] = fe.amount.sum() * 12 * 10000 / s.aum.sum()
    ok = last(s)
    ok = ok[ok.is_return_suspect != 1]
    o["AUM-Weighted Alpha"] = (ok.aum * ok.active_alpha_ytd.fillna(0)).sum() / ok.aum.sum()  # DAX: blank alpha adds 0
    a = o["AUM-Weighted Alpha"]
    o["Alpha Signal"] = "Outperforming" if a >= 0.02 else ("Lagging" if a <= -0.02 else "In line")
    return o


def build(snap, fees, txn):
    rows = []
    def add(slc, vals, keep):
        rows.extend({"measure": k, "slice": slc, "pandas_value": vals[k]} for k in keep)
    firm = measures(snap, fees, txn)
    add(str(YEAR), firm, ["Ending AUM", "AUM YoY %", "Net Flows", "Market Change", "Organic Growth Rate"])
    for t in sorted(snap.client_tier.dropna().unique()):
        add(f"{t} {YEAR}", measures(snap, fees, txn, tier=t), ["Net Flows", "Market Change"])
    for r in sorted(snap.region.dropna().unique()):
        add(f"{r} {YEAR}", measures(snap, fees, txn, region=r), ["Net Flows", "Market Change"])
    add(f"{P2_TIER} {YEAR} (Page 2)", measures(snap, fees, txn, tier=P2_TIER),
        ["Ending AUM", "Ending Clients", "Avg AUM per Client", "Fee Yield (bps)", "AUM-Weighted Alpha", "Alpha Signal"])
    return pd.DataFrame(rows)


def reconcile(pdv, pbi_path):
    pbi = pd.read_csv(pbi_path, dtype={"slice": str, "value": str})
    pbi.columns = [c.strip().lower() for c in pbi.columns]
    pbi["measure"], pbi["slice"] = pbi.measure.str.strip(), pbi["slice"].str.strip()
    pbi = pbi.rename(columns={"value": "powerbi_value"})
    df = pdv.merge(pbi[["measure", "slice", "powerbi_value"]], on=["measure", "slice"], how="outer", indicator=True)

    def cmp(r):
        if r._merge != "both" or pd.isna(r.powerbi_value) or str(r.powerbi_value).strip() == "":
            return pd.Series({"abs_diff": np.nan, "match": False})
        if r.measure in TEXT:
            return pd.Series({"abs_diff": np.nan, "match": str(r.powerbi_value).strip() == r.pandas_value})
        p = float(str(r.powerbi_value).replace(",", "").replace("$", "").replace("%", ""))
        if "%" in str(r.powerbi_value):
            p /= 100
        d = abs(p - float(r.pandas_value))
        return pd.Series({"abs_diff": d, "match": bool(d <= tolerance(r.measure) + 1e-9)})

    df[["abs_diff", "match"]] = df.apply(cmp, axis=1)
    return df[["measure", "slice", "powerbi_value", "pandas_value", "abs_diff", "match"]]


def extract_check(rec):
    ex = pd.read_csv(ROOT / "data" / "growth_extract.csv")
    ex = ex[ex.year == YEAR]
    rows = []
    for col, label in (("client_tier", "tier"), ("region", "region")):
        g = ex.groupby(col)[["net_flows", "market_change"]].sum()
        for k, r in g.iterrows():
            for m, c in (("Net Flows", "net_flows"), ("Market Change", "market_change")):
                pv = rec.loc[(rec.measure == m) & (rec.slice == f"{k} {YEAR}"), "pandas_value"]
                pv = float(pv.iloc[0]) if len(pv) else np.nan
                rows.append({"level": label, "segment": k, "measure": m, "extract_value": r[c],
                             "reconciliation_value": pv, "abs_diff": abs(r[c] - pv),
                             "match": bool(abs(r[c] - pv) <= 0.01 + 1e-6)})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT.parent / "hw04" / "data" / "clean"))
    a = ap.parse_args()
    snap, fees, txn = load(a.data)
    pdv = build(snap, fees, txn)
    REPORTS.mkdir(exist_ok=True)
    rec = reconcile(pdv, REPORTS / "powerbi_values.csv")
    rec.to_csv(REPORTS / "kpi_reconciliation.csv", index=False)
    print(f"Reconciliation: {len(rec)} rows, {int(rec.match.sum())} match")
    bad = rec[~rec.match]
    if len(bad):
        print(bad.to_string(index=False))
    ec = extract_check(rec)
    ec.to_csv(REPORTS / "extract_check.csv", index=False)
    print(f"\nExtract check: {len(ec)} rows, {int(ec.match.sum())} match")


if __name__ == "__main__":
    main()
