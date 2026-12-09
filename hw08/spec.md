# HW8 App Spec: Wildcat Capital Insights

Managing director's request: *"Give us one app where we can see how the firm, each advisor and each client is doing, and trust the numbers."*

The app rebuilds my Assignment 7 Power BI report ("Where did 2024 growth come from?") in Streamlit. It extends that report with advisor and client drill-downs and puts every KPI in one tested module (`wildcat/metrics.py`).

## 1. Users and questions

| Page | Who opens it | The one question it answers |
|---|---|---|
| **Growth Overview** | Managing director | Where did this year's AUM growth come from: markets or new money? Which tiers and regions drove it? |
| **Advisor Explorer** | MD and regional heads | How is each advisor doing (size, growth, pricing, alpha), and who prices below the firm? |
| **Client Explorer** | Advisors and client-service staff | Which clients match my criteria, and is this client beating their benchmark? |
| **About** | Anyone, including auditors | What does each number mean, what are the limits of the data, and can I trust the summary? |

## 2. Design from Power BI

The Assignment 7 page screenshots are in `design/`: `a7_page1_growth_drivers.png` and `a7_page2_segment_detail.png`. The side-by-side image is `design/side_by_side_growth.png`.

### A7 Page 1, Growth Drivers → **Growth Overview**

| Power BI visual | Streamlit element | Add / change |
|---|---|---|
| Year slicer (showed "(Blank)") | Sidebar `st.selectbox("Year", key="year")` built from years in the data | **Change:** no blank option is possible (A7 feedback) |
| (missing second slicer) | Sidebar `st.multiselect` for **Client tier** and **Region** | **Add:** three shared filters (A7 feedback: "only one slicer") |
| Ending AUM card (no YoY) | `st.metric` with `delta="+19.6% vs. 2023"` | **Change:** YoY comparison added (A7 feedback) |
| Net Flows, Market Change, Organic Growth cards | `st.metric` × 3 with `help=` definitions | Formatted as $B/$M/% via `money()` / `pct()` |
| Static title text box | `st.subheader(growth_headline(...))` | **Change:** the insight title is computed, so it is correct for 2022 ("AUM fell…") and 2020 ("no prior year") |
| Firm stacked bar | Plotly bar waterfall: Net flows → Market change → AUM change | **Change:** a true bridge with its own colour per step and an insight title |
| Tier stacked bar, region stacked bar (default titles) | Plotly horizontal stacked bars, sorted, from zero, labelled "$1,581M · 0.5% new money" | **Change:** insight titles instead of default titles (A7 feedback); flow share shown as a label, not only in the tooltip |
| (none) | 60-month AUM trend with the selected year highlighted | **Add** |
| Market Change caveat text box | `st.caption` | Same |

### A7 Page 2, Segment Detail (drill-through) → **Advisor Explorer** and **Client Explorer**

| Power BI visual | Streamlit element | Add / change |
|---|---|---|
| Drill-through on tier | Sidebar tier filter + `st.selectbox` drill into one advisor | **Change:** drills to the advisor, the level the MD manages |
| Static subtitle text box | `st.subheader` built from the selection, plus a filter caption on every page | **Change:** dynamic (A7 feedback) |
| Cards: Ending AUM, Clients, Avg AUM, Fee Yield, Alpha + Signal | `st.metric` × 4 for the advisor (fee yield with gap vs. firm) | **Add:** gap vs. firm |
| (none) | **Scorecard table** for all advisors with `st.column_config` (ProgressColumn for AUM, bps, %), gap vs. firm and a flag | **Add** |
| Line chart: AUM vs. LY | Plotly line chart: this year (navy) vs. last year (dashed grey) | Same design |
| Top 10 table (client_id only) | `st.dataframe` with **client names**, tier, risk profile, AUM, YoY, alpha | **Change:** names instead of IDs (A7 feedback) |
| (none) | Client Explorer: risk / AUM-range / suspect filters, name search, client list, **CSV download**, client return vs. benchmark chart | **Add** |

**About page (new):** KPI definitions, data limitations, and the audited AI-assisted summary. **Tests (new):** `tests/test_metrics.py`. Power BI had no automated tests.

**Alt text (A7 feedback):** every chart has an insight title that states its finding in words, and every number has a text equivalent in a card or table. Colour is never the only cue.

## 3. Data plan

| Table (built in `wildcat/data.py`) | Grain | Used by |
|---|---|---|
| `build_monthly()` | month × client tier × advisor (60 × 3 × 25 = **4,500 rows**); advisor name and region attached | Growth Overview, Advisor Explorer |
| `client_snapshots()` | client × month (129,547 rows), with client name, tier, risk profile, advisor, region, benchmark name | Client Explorer, advisor top-10 table |

| Measure | Type | Rule |
|---|---|---|
| `aum`, `clients` | **Balance** | Take the last month in the selection; never sum across months |
| `alpha_num`, `alpha_den` | Balance parts | Last month only; rows with `is_return_suspect = 0` only |
| `fees`, `fee_basis`, `deposits`, `withdrawals`, `net_flows` | **Flow** | Sum over the months in the selection |
| Fee yield, effective fee rate, YoY, organic growth, alpha | **Rate** | Recompute from the sums above, never average |
| Market Change | Derived | (Ending AUM − Ending AUM LY) − Net Flows; NaN when there is no prior year (2020) |

Region comes from each fact row's `advisor_id` (as in Assignments 6–7). Net flows = Deposits − Withdrawals only.

## 4. Shared state

| Filter | Where | Key | Scope |
|---|---|---|---|
| Year (default = latest, 2024) | Sidebar, `streamlit_app.py` | `year` | All pages |
| Client tier (default = all) | Sidebar | `tiers` | All pages |
| Region (default = all) | Sidebar | `regions` | All pages |
| Advisor drill-down | Advisor Explorer | `advisor_pick` | Page only |
| Risk profile, AUM range, exclude suspect, name search | Client Explorer | `cx_risk`, `cx_aum`, `cx_excl`, `cx_name` | Page only |
| Client detail | Client Explorer | `cx_pick` | Page only |

The sidebar widgets live in the entry point and always render, so their `key=` values in `st.session_state` persist across pages. An empty selection (for example, no tiers) shows `st.warning` and `st.stop()` on every page.
