"""About — KPI definitions, data limitations, and the audited AI-assisted summary (static text, no API calls)."""
import pandas as pd
import streamlit as st

from wildcat import ui

st.title("About this app")
ui.filter_caption()
st.markdown(
    "Wildcat Capital Insights rebuilds the Assignment 7 Power BI report *“Where did 2024 growth come from?”* "
    "as a web app, and adds advisor and client drill-downs. Every KPI comes from one tested Python module "
    "(`wildcat/metrics.py`), so the app, the tests and the Power BI report use the same definitions."
)

st.header("KPI definitions")
defs = pd.DataFrame([
    ("Ending AUM", "Balance", "Sum of AUM at the last month in the selection (December). Never summed across months.", "ending_aum"),
    ("Ending AUM LY", "Balance", "Ending AUM for the same segment one year earlier. Blank for 2020 (first year).", "growth_split"),
    ("AUM YoY %", "Rate", "(Ending AUM − Ending AUM LY) ÷ Ending AUM LY", "growth_split"),
    ("Net Flows", "Flow", "Deposits − Withdrawals in the year. Dividends, buys, sells and fees are not flows.", "net_flows"),
    ("Market Change", "Derived", "(Ending AUM − Ending AUM LY) − Net Flows", "growth_split"),
    ("Organic Growth", "Rate", "Net Flows ÷ Ending AUM LY", "growth_split"),
    ("Ending Clients", "Balance", "Clients with a snapshot in the last month of the selection", "ending_clients"),
    ("Total Fees", "Flow", "Sum of fee amounts in the year", "total_fees"),
    ("Fee Yield (bps)", "Rate", "Total Fees × 12 × 10,000 ÷ sum of monthly AUM (fees over average AUM)", "fee_yield_bps"),
    ("Effective Fee Rate (bps)", "Rate", "Total Fees × 12 × 10,000 ÷ sum of fee basis (the AUM each fee was charged on), as in ICE 13", "effective_fee_rate_bps"),
    ("AUM-Weighted Alpha", "Rate", "Σ(AUM × active alpha YTD) ÷ Σ AUM at the last month, suspect returns excluded", "weighted_alpha"),
    ("Alpha Signal", "Label", "Outperforming ≥ +2%, Lagging ≤ −2%, otherwise In line", "alpha_signal"),
    ("Gap vs. firm (bps)", "Rate", "Advisor fee yield − firm fee yield under the same filters; flagged at ±3 bps", "advisor_scorecard / fee_flag"),
], columns=["KPI", "Type", "Definition", "Function"])
st.dataframe(defs, hide_index=True, width="stretch",
             column_config={"Definition": st.column_config.TextColumn(width="large")})
st.caption("Rates are always recomputed from sums, never averaged across advisors or months.")

st.header("Data limitations")
st.markdown(
    "- **Synthetic data.** Wildcat Capital is a fictional firm; the CSVs are the course dataset "
    "(the Wildcat Capital Clean CSVs from ICE 13), 2020–2024, 2,500 clients and 25 advisors.\n"
    "- **Market Change is a residual.** It is everything not explained by net new money: investment "
    "performance *plus* dividends, fees and other cash effects. It is not a pure market return.\n"
    "- **Suspect returns.** 3,875 client-month snapshots are flagged `is_return_suspect = 1`. They count in "
    "AUM but are excluded from every alpha figure.\n"
    "- **2020 has no prior year**, so YoY, Market Change and Organic Growth show *n/a* for 2020.\n"
    "- **Region** is the advisor's region on each fact row. 75 clients have no recorded risk profile (*Unknown*)."
)

st.header("Summary for the managing director")
st.info("**AI-assisted and audited.** Drafted by Claude from the verified 2024 numbers below, then edited "
        "and checked number by number against the tests. Static text: no live AI calls.", icon="🤖")
st.markdown(
    """
> In 2024 Wildcat Capital's assets under management grew **19.6%** to **$12.73B**, up **$2.08B** from
> $10.64B a year earlier. Almost all of that growth came from markets: market change added **$2.01B**,
> about **96%** of the increase, while net new money (deposits minus withdrawals) added only **$77.5M**,
> an organic growth rate of **0.73%**. UHNW clients hold **$9.65B**, about three quarters of AUM, and
> drove **$1.58B** of the gain, almost entirely through market change. Retail is the only tier where new
> money made up about half of growth, but it holds just 4% of assets. Every region grew, led by the
> Northeast and Mid-Atlantic. The firm earned **$48.7M** in fees, a **43.2 bps** fee yield, and portfolios
> beat their benchmarks by **1.45%** on an AUM-weighted basis. Markets carried 2024; new money is the
> growth lever the firm controls.
"""
)

st.subheader("Audit: every number in the summary")
audit = pd.DataFrame([
    ("$12.73B Ending AUM", "metrics.ending_aum", "test_firm_2024_kpis · README reconciliation row 1"),
    ("19.6% growth", "metrics.growth_split → aum_yoy", "test_growth_split_2024"),
    ("$10.64B a year earlier", "metrics.growth_split → ending_aum_ly", "test_growth_split_2024"),
    ("$2.08B increase", "metrics.growth_split → aum_change", "test_growth_split_2024 (flows + market = change)"),
    ("$2.01B market change", "metrics.growth_split → market_change", "test_growth_split_2024 · README row 3"),
    ("96% from markets", "market_change ÷ aum_change", "2,007.1 ÷ 2,084.6 = 96.3% (Growth Overview chart title)"),
    ("$77.5M net flows", "metrics.net_flows", "test_firm_2024_kpis · README row 2"),
    ("0.73% organic growth", "metrics.growth_split → organic_growth", "test_growth_split_2024"),
    ("$9.65B UHNW AUM", "metrics.ending_aum (UHNW)", "test_segment_uhnw_and_region"),
    ("$1.58B UHNW gain", "metrics.split_by(…, 'client_tier')", "UHNW flows + market change: 8.1M + 1,572.5M"),
    ("Retail ≈ half from new money; 4% of assets", "metrics.split_by → flow_share", "Retail 51.6%; $533M ÷ $12,730M = 4.2%"),
    ("Northeast, Mid-Atlantic lead", "metrics.split_by(…, 'region')", "Northeast $735M, Mid-Atlantic $621M AUM change"),
    ("$48.7M fees", "metrics.total_fees", "test_firm_2024_kpis"),
    ("43.2 bps fee yield", "metrics.fee_yield_bps", "test_firm_2024_kpis"),
    ("1.45% alpha", "metrics.weighted_alpha", "test_alpha_excludes_suspect_returns"),
], columns=["Number", "Metric function", "Test or reconciliation"])
st.dataframe(audit, hide_index=True, width="stretch")
