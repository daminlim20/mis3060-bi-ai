"""HW7 Part A.5 - build data/growth_extract.csv with pandas (independent of Power BI).

Usage (from the hw07/ folder):
    python scripts/00_make_extract.py --data ../hw04/data/clean

Reads:  <data>/fact_portfolio_snapshot.csv, fact_transactions.csv, dim_client.csv, dim_advisor.csv
        (the same clean Wildcat CSVs that hw06/scripts/01_reconcile_measures.py reads)
Writes: data/growth_extract.csv - one row per year x client_tier x region (75 rows)

Model rules reproduced from the Power BI star (hw05/star_design.md):
  * Region comes from the FACT row's advisor_id -> dim_advisor[region]
    (active relationship; dim_client[advisor_id] -> dim_advisor is inactive).
  * Client tier comes from fact[client_id] -> dim_client[client_tier].
  * ending_aum   = SUM(aum) on the December snapshot of the year   (= [Ending AUM], LASTNONBLANK)
  * ending_aum_ly= the same segment's December balance a year earlier (= SAMEPERIODLASTYEAR)
  * net_flows    = Deposits - Withdrawals by txn_date year          (= [Net Flows])
  * market_change= ending_aum - ending_aum_ly - net_flows           (= [Market Change])
    2020 (first year) is left blank on purpose; [Market Change] in Power BI is guarded with
    IF ( ISBLANK ( [Ending AUM LY] ), BLANK (), ... ) so it is blank there too.
"""
import argparse
import itertools
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "growth_extract.csv"


def load(data_dir):
    d = Path(data_dir)
    snap = pd.read_csv(d / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"])
    txn = pd.read_csv(d / "fact_transactions.csv", parse_dates=["txn_date"])
    client = pd.read_csv(d / "dim_client.csv")[["client_id", "client_tier"]]
    advisor = pd.read_csv(d / "dim_advisor.csv")[["advisor_id", "region"]]
    for name, df in (("snapshot", snap), ("transactions", txn)):
        n = len(df)
        df = df.merge(client, on="client_id", how="left", validate="many_to_one")
        df = df.merge(advisor, on="advisor_id", how="left", validate="many_to_one")
        missing = df[["client_tier", "region"]].isna().any(axis=1).sum()
        if len(df) != n or missing:
            raise ValueError(f"{name}: join changed row count or left {missing} rows without tier/region")
        if name == "snapshot":
            snap = df
        else:
            txn = df
    return snap, txn, sorted(client.client_tier.unique()), sorted(advisor.region.unique())


def build(snap, txn, tiers, regions):
    keys = ["year", "client_tier", "region"]

    # Balance: December snapshot of each year
    dec = snap[snap.snapshot_date.dt.month == 12].copy()
    dec["year"] = dec.snapshot_date.dt.year
    if dec.groupby("year").snapshot_date.nunique().max() != 1:
        raise ValueError("more than one December snapshot date in a year")
    bal = dec.groupby(keys, as_index=False).aum.sum().rename(columns={"aum": "ending_aum"})

    # Flow: deposits minus withdrawals over the calendar year
    t = txn[txn.txn_type.isin(["Deposit", "Withdrawal"])].copy()
    t["year"] = t.txn_date.dt.year
    t["signed"] = np.where(t.txn_type == "Deposit", t.amount, -t.amount)
    flows = t.groupby(keys, as_index=False).signed.sum().rename(columns={"signed": "net_flows"})

    # Full 75-row grid so no segment silently disappears
    years = sorted(dec.year.unique())
    grid = pd.DataFrame(list(itertools.product(years, tiers, regions)), columns=keys)
    df = grid.merge(bal, on=keys, how="left").merge(flows, on=keys, how="left")

    # Claude Code review #2: the December rule must equal LASTNONBLANK. Fail loudly if a year
    # has no December snapshot or any segment has no December balance (Power BI would fall back).
    snap_years = set(snap.snapshot_date.dt.year.unique())
    if snap_years != set(years):
        raise ValueError(f"years without a December snapshot: {sorted(snap_years - set(years))}")
    if df.ending_aum.isna().any():
        raise ValueError("segments with no December balance:\n" + df[df.ending_aum.isna()][keys].to_string())

    # Prior-year balance of the same segment (blank for the first year)
    prev = bal.assign(year=bal.year + 1).rename(columns={"ending_aum": "ending_aum_ly"})
    df = df.merge(prev, on=keys, how="left")
    df.loc[df.year == years[0], "ending_aum_ly"] = np.nan
    # A segment with an LY balance but no flows had zero flows, not unknown flows
    df["net_flows"] = df.net_flows.fillna(0.0)
    df["market_change"] = df.ending_aum - df.ending_aum_ly - df.net_flows
    return df[keys + ["ending_aum", "ending_aum_ly", "net_flows", "market_change"]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT.parent / "hw04" / "data" / "clean"),
                    help="folder with the Wildcat Capital clean CSVs (same as Assignment 6)")
    args = ap.parse_args()
    snap, txn, tiers, regions = load(args.data)
    df = build(snap, txn, tiers, regions)
    OUT.parent.mkdir(exist_ok=True)
    df.round(2).to_csv(OUT, index=False)

    print(f"Wrote {OUT} ({len(df)} rows; expected {len(df.year.unique()) * len(tiers) * len(regions)})")
    firm = df.groupby("year")[["ending_aum", "ending_aum_ly", "net_flows", "market_change"]].sum(min_count=1)
    print("\nFirm level by year (balances summed across segments within ONE year only):")
    print(firm.map(lambda v: f"{v:,.2f}" if pd.notna(v) else "").to_string())
    print("\nEmpty segments (no December balance):", int(df.ending_aum.isna().sum()))


if __name__ == "__main__":
    main()
