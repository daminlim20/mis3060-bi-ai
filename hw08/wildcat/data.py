"""Wildcat Capital data layer: load the clean CSVs and build the tables the app uses.

No Streamlit here either: streamlit_app.py wraps these functions in @st.cache_data,
so the raw facts are read once per session and pages only see the aggregated tables.
"""
from pathlib import Path

import pandas as pd

# data.py lives in hw08/wildcat/, so the data folder is one level up: hw08/data/wildcat
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "wildcat"

TABLES = [
    "dim_advisor",
    "dim_client",
    "dim_benchmark",
    "fact_portfolio_snapshot",
    "fact_fees",
    "fact_transactions",
]
KEYS = ["year", "month", "client_tier", "advisor_id"]


def load_tables(data_dir: Path = DATA_DIR) -> dict:
    """Read the six Wildcat Capital Clean CSVs into a dict of DataFrames keyed by table name."""
    data_dir = Path(data_dir)
    t = {name: pd.read_csv(data_dir / f"{name}.csv") for name in TABLES}
    t["fact_portfolio_snapshot"]["snapshot_date"] = pd.to_datetime(t["fact_portfolio_snapshot"]["snapshot_date"])
    t["fact_fees"]["fee_date"] = pd.to_datetime(t["fact_fees"]["fee_date"])
    t["fact_transactions"]["txn_date"] = pd.to_datetime(t["fact_transactions"]["txn_date"])
    adv = t["dim_advisor"]
    adv["advisor_name"] = adv["first_name"] + " " + adv["last_name"]
    cli = t["dim_client"]
    cli["client_name"] = cli["first_name"] + " " + cli["last_name"]
    cli["risk_profile"] = cli["risk_profile"].fillna("Unknown")  # course data already uses "Unknown"
    return t


def _add_tier_and_period(df: pd.DataFrame, date_col: str, clients: pd.DataFrame) -> pd.DataFrame:
    """Attach client_tier (from dim_client) and year/month (from the fact's own date)."""
    out = df.merge(clients[["client_id", "client_tier"]], on="client_id", how="left", validate="many_to_one")
    out["year"] = out[date_col].dt.year
    out["month"] = out[date_col].dt.month
    return out


def build_monthly(t: dict) -> pd.DataFrame:
    """Month x client tier x advisor table (4,500 rows): AUM and clients are balances; fees, fee_basis and flows are sums.

    alpha_num = sum(aum * active_alpha_ytd) and alpha_den = sum(aum), both over rows with is_return_suspect = 0
    and a non-missing alpha.
    Region comes from the fact row's advisor_id (as in Assignments 6-7).
    """
    cli = t["dim_client"]
    snap = _add_tier_and_period(t["fact_portfolio_snapshot"], "snapshot_date", cli)
    fees = _add_tier_and_period(t["fact_fees"], "fee_date", cli)
    txn = _add_tier_and_period(t["fact_transactions"], "txn_date", cli)

    # Alpha uses only rows with a trusted, non-missing return (num and den use the same rows)
    ok = (snap["is_return_suspect"] == 0) & snap["active_alpha_ytd"].notna()
    snap["alpha_num"] = (snap["aum"] * snap["active_alpha_ytd"]).where(ok, 0.0)
    snap["alpha_den"] = snap["aum"].where(ok, 0.0)
    s = snap.groupby(KEYS).agg(
        aum=("aum", "sum"),
        clients=("client_id", "nunique"),
        alpha_num=("alpha_num", "sum"),
        alpha_den=("alpha_den", "sum"),
    )
    f = fees.groupby(KEYS).agg(fees=("amount", "sum"), fee_basis=("aum_basis", "sum"))  # as in ICE 13
    txn["deposits"] = txn["amount"].where(txn["txn_type"] == "Deposit", 0.0)
    txn["withdrawals"] = txn["amount"].where(txn["txn_type"] == "Withdrawal", 0.0)
    x = txn.groupby(KEYS).agg(deposits=("deposits", "sum"), withdrawals=("withdrawals", "sum"))

    # Full grid so every month x tier x advisor exists (60 x 3 x 25 = 4,500), zeros where there is no activity
    years = sorted(snap["year"].unique())
    grid = pd.MultiIndex.from_product(
        [years, range(1, 13), sorted(cli["client_tier"].dropna().unique()), sorted(t["dim_advisor"]["advisor_id"])],
        names=KEYS,
    )
    m = s.join(f, how="outer").join(x, how="outer").reindex(grid).fillna(0.0).reset_index()
    m["clients"] = m["clients"].astype(int)
    m["net_flows"] = m["deposits"] - m["withdrawals"]
    adv = t["dim_advisor"][["advisor_id", "advisor_name", "region"]]
    m = m.merge(adv, on="advisor_id", how="left", validate="many_to_one")
    m["period"] = m["year"] * 100 + m["month"]
    return m


def client_snapshots(t: dict) -> pd.DataFrame:
    """Client-month rows with client name, tier, risk profile, advisor, region and benchmark name (Client Explorer)."""
    snap = t["fact_portfolio_snapshot"].copy()
    cli = t["dim_client"][["client_id", "client_name", "client_tier", "risk_profile"]]
    adv = t["dim_advisor"][["advisor_id", "advisor_name", "region"]]
    bm = t["dim_benchmark"][["benchmark_id", "name"]].rename(columns={"name": "benchmark_name"})
    out = (
        snap.merge(cli, on="client_id", how="left", validate="many_to_one")
        .merge(adv, on="advisor_id", how="left", validate="many_to_one")
        .merge(bm, on="benchmark_id", how="left", validate="many_to_one")
    )
    out["year"] = out["snapshot_date"].dt.year
    out["month"] = out["snapshot_date"].dt.month
    out["period"] = out["year"] * 100 + out["month"]
    cols = [
        "client_id", "client_name", "client_tier", "risk_profile", "advisor_id", "advisor_name", "region",
        "benchmark_name", "snapshot_date", "year", "month", "period", "aum", "return_ytd",
        "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect",
    ]
    return out[cols]
