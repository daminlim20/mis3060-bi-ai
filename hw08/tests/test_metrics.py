"""Tests for wildcat/metrics.py against the verified Assignment 6 values (pandas, from the clean CSVs).

Run from hw08/:  pytest -q
Data: the course Wildcat Capital Clean CSVs (ICE 13). Expected values were computed independently from
the raw CSVs and match ICE 13 check_data.py and hw06/hw07 pandas values, not the .pbix files.
"""
import math

import pytest

from wildcat import data, metrics as M

CENT = 0.01      # currency tolerance
RATE = 1e-6      # ratio tolerance
BPS = 0.001      # bps tolerance


@pytest.fixture(scope="module")
def monthly():
    return data.build_monthly(data.load_tables())


@pytest.fixture(scope="module")
def y2024(monthly):
    return monthly[monthly["year"] == 2024]


def test_monthly_grain(monthly):
    """build_monthly is month x tier x advisor: 60 x 3 x 25 = 4,500 rows, one row per key."""
    assert len(monthly) == 4500
    assert not monthly.duplicated(["year", "month", "client_tier", "advisor_id"]).any()


def test_firm_2024_kpis(y2024):
    """ICE 13 Checkpoint 2b / Assignment 6: firm-level 2024 KPIs."""
    assert M.ending_aum(y2024) == pytest.approx(12_729_572_078.86, abs=CENT)
    assert M.total_fees(y2024) == pytest.approx(48_714_005.93, abs=CENT)
    assert M.net_flows(y2024) == pytest.approx(77_513_055.26, abs=CENT)
    assert M.effective_fee_rate_bps(y2024) == pytest.approx(45.532, abs=BPS)   # ICE 13: 45.5 bps
    assert M.fee_yield_bps(y2024) == pytest.approx(43.154, abs=BPS)
    assert M.ending_clients(y2024) == 2325


def test_growth_split_2024(monthly):
    """2024 growth split: Market Change and Organic Growth (Assignment 7 Page 1 cards)."""
    g = M.growth_split(monthly, 2024)
    assert g["ending_aum_ly"] == pytest.approx(10_644_971_737.00, abs=CENT)
    assert g["aum_yoy"] == pytest.approx(0.195830, abs=RATE)
    assert g["market_change"] == pytest.approx(2_007_087_286.60, abs=CENT)
    assert g["organic_growth"] == pytest.approx(0.0072817, abs=RATE)
    # the parts add back to the change
    assert g["net_flows"] + g["market_change"] == pytest.approx(g["aum_change"], abs=CENT)


def test_segment_uhnw_and_region(monthly):
    """One client tier (UHNW) and one region (Northeast), 2024."""
    u = monthly[monthly["client_tier"] == "UHNW"]
    u24 = u[u["year"] == 2024]
    assert M.ending_aum(u24) == pytest.approx(9_647_598_426.64, abs=CENT)
    assert M.ending_clients(u24) == 244
    assert M.fee_yield_bps(u24) == pytest.approx(36.142, abs=BPS)
    assert M.growth_split(u, 2024)["market_change"] == pytest.approx(1_572_474_887.34, abs=CENT)
    ne = monthly[monthly["region"] == "Northeast"]
    assert M.growth_split(ne, 2024)["net_flows"] == pytest.approx(32_200_393.44, abs=CENT)


def test_trap_ending_aum_is_not_sum_of_months(y2024):
    """Trap: AUM is a balance. Summing 12 month-ends gives ~$135B, not the $12.7B ending balance."""
    naive = y2024["aum"].sum()
    assert naive == pytest.approx(11_288_320_315.31 * 12, abs=1.0)   # avg monthly AUM x 12
    assert M.ending_aum(y2024) != pytest.approx(naive, rel=0.01)
    assert M.ending_aum(y2024) < naive / 10


def test_first_year_has_no_prior_year(monthly):
    """2020 is the first year: LY, YoY, Market Change and Organic Growth are NaN (not zero)."""
    g = M.growth_split(monthly, 2020)
    assert g["ending_aum"] == pytest.approx(8_130_190_789.37, abs=CENT)
    for k in ("ending_aum_ly", "aum_yoy", "market_change", "organic_growth"):
        assert math.isnan(g[k]), k


def test_alpha_excludes_suspect_returns(monthly):
    """AUM-weighted alpha uses only is_return_suspect = 0 rows (the HW6 DAX bug kept only suspect rows)."""
    u24 = monthly[(monthly["client_tier"] == "UHNW") & (monthly["year"] == 2024)]
    a = M.weighted_alpha(u24)
    assert a == pytest.approx(0.0140966, abs=RATE)
    assert M.alpha_signal(a) == "In line"
    firm = M.weighted_alpha(monthly[monthly["year"] == 2024])
    assert firm == pytest.approx(0.0144799, abs=RATE)   # HW6: 1.45%
    # alpha_den excludes suspect rows, so it is smaller than total AUM at the last month
    last = monthly[(monthly["year"] == 2024) & (monthly["month"] == 12)]
    assert last["alpha_den"].sum() < last["aum"].sum()


def test_rates_recomputed_not_averaged(monthly):
    """Firm fee yield is recomputed from sums, not the average of the advisors' rates."""
    y = monthly[monthly["year"] == 2024]
    per_adv = [M.fee_yield_bps(g) for _, g in y.groupby("advisor_id")]
    assert M.fee_yield_bps(y) != pytest.approx(sum(per_adv) / len(per_adv), abs=BPS)


def test_market_change_negative_in_2022(monthly):
    """2022: AUM fell, Market Change is negative and money() shows the sign first."""
    g = M.growth_split(monthly, 2022)
    assert g["market_change"] < 0
    assert M.money(g["market_change"]).startswith("-$")


@pytest.mark.parametrize("value, expected", [
    (12_729_572_078.86, "$12.73B"),
    (77_513_055.26, "$77.5M"),
    (-1_234_567, "-$1.2M"),
    (-950, "-$950"),
    (float("nan"), "n/a"),
    (None, "n/a"),
])
def test_money_format(value, expected):
    """money(): sign first for negatives, n/a for missing."""
    assert M.money(value) == expected


def test_alpha_signal_thresholds():
    """Alpha Signal thresholds are +/-2%."""
    assert M.alpha_signal(0.02) == "Outperforming"
    assert M.alpha_signal(-0.02) == "Lagging"
    assert M.alpha_signal(0.0141) == "In line"
    assert M.alpha_signal(float("nan")) == "n/a"


def test_client_alpha_reconciles_to_monthly(monthly):
    """Client-level alpha (Client Explorer) equals the monthly-table alpha for Dec 2024: one definition, two grains."""
    cs = data.client_snapshots(data.load_tables())
    dec = cs[cs["period"] == 202412]
    assert M.client_alpha(dec) == pytest.approx(M.weighted_alpha(monthly[monthly["year"] == 2024]), abs=1e-12)


def test_gap_vs_firm_uses_same_filters(monthly):
    """Gap vs. firm compares with the firm under the same filters, so a UHNW filter does not flag everyone."""
    sc = M.advisor_scorecard(monthly, 2024)
    firm = M.fee_yield_bps(monthly[monthly["year"] == 2024])
    assert (sc["gap_vs_firm_bps"] - (sc["fee_yield_bps"] - firm)).abs().max() < 1e-9
    assert sc["flag"].value_counts().to_dict() == {"In line": 21, "Above firm": 3, "Below firm": 1}
    uhnw = M.advisor_scorecard(monthly[monthly["client_tier"] == "UHNW"], 2022)
    assert (uhnw["flag"] == "Below firm").sum() < len(uhnw)


def test_split_headline_handles_decline(monthly):
    """2022 (AUM fell): split titles describe the decline and never quote a 'share of growth'."""
    t = M.split_by(monthly, 2022, "client_tier")
    assert t["flow_share"].isna().all()
    h = M.split_headline(t, "client_tier")
    assert "lost the most" in h and "growth" not in h
    assert "added the most" in M.split_headline(M.split_by(monthly, 2024, "region"), "region")


def test_headline_zero_change():
    """An AUM change of exactly 0 gives a neutral headline, not 'nan%'."""
    gs = {"aum_change": 0.0, "market_change": -5e6, "net_flows": 5e6}
    h = M.growth_headline(gs, 2024)
    assert "unchanged" in h and "nan" not in h
