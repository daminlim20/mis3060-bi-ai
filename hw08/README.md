# HW8: Wildcat Capital Insights (Multi-Page Streamlit App)

**Live app:** `https://<your-app-name>.streamlit.app`  ← *paste your Streamlit Community Cloud URL here*

The app rebuilds my Assignment 7 Power BI report ("Where did 2024 growth come from?") as a public web app. It adds advisor and client drill-downs, and every KPI comes from one tested Python module.

## Pages

| Page | What it answers | Replaces / extends |
|---|---|---|
| **Growth Overview** | Where did the year's AUM growth come from: markets or new money? Which tiers and regions drove it? | **Replaces A7 Page 1** (Growth Drivers): KPI cards with YoY, flows-vs-market bridge, tier and region split, plus a new AUM trend |
| **Advisor Explorer** | How is each advisor doing, and who prices below the firm? | **Extends A7 Page 2** (Segment Detail): scorecard for all 25 advisors, gap vs. firm and flag, drill into one advisor (KPIs, trend vs. LY, top 10 clients **by name**) |
| **Client Explorer** | Which clients match my criteria, and does this client beat their benchmark? | **New**: risk / AUM / suspect-return filters, name search, CSV download, return vs. benchmark chart |
| **About** | What does each number mean, and can I trust the summary? | **New**: KPI definitions, data limitations, audited AI-assisted summary |

Shared sidebar filters (**Year, Client tier, Region**) apply to every page and are stored in `st.session_state` with `key=`. Every page shows a caption with the active filters.

## Structure
```
hw08/
├── streamlit_app.py        # page config, cached load, shared sidebar, st.navigation
├── app_pages/              # 1_growth_overview, 2_advisor_explorer, 3_client_explorer, 4_about
├── wildcat/
│   ├── data.py             # load_tables, build_monthly (4,500 rows), client_snapshots
│   ├── metrics.py          # KPI functions: no Streamlit code
│   └── ui.py               # shared Streamlit helpers (captions, empty states, chart style)
├── tests/test_metrics.py   # 20 pytest tests
├── conftest.py             # empty: lets pytest import wildcat/
├── data/wildcat/*.csv      # 6 Wildcat Capital Clean CSVs (course data, from the ICE 13 project)
├── design/                 # A7 screenshots, Power BI → Streamlit map, side-by-side image
├── screenshots/            # one screenshot per page, 2024 default filters
├── .streamlit/config.toml  # theme (also copied to the repo root for Community Cloud)
├── requirements.txt · .gitignore · spec.md · claude/ai_use_log.md
```

**Data source:** the six course Wildcat Capital Clean CSVs from the ICE 13 project (`ice13_cont-main.zip`), with `dim_benchmark` added. They reproduce the ICE 13 `check_data.py` output exactly: 4,500 rows; 2024 Ending AUM $12.73B, fees $48.7M, net flows $77.5M, effective fee rate 45.5 bps. My own HW4 clean output gives the same AUM, fees and flows, but flags fewer suspect returns (1,475 vs. 3,875), so its firm alpha differs (1.47% vs. 1.45%). The app uses the course data so it matches ICE 13 and Assignment 6.

## Run locally and test
From the `hw08/` folder, with the repo `.venv` active:
```bash
pip install -r requirements.txt      # streamlit, pandas, plotly
pip install pytest                   # testing only (not in requirements.txt)
pytest -q                            # run the tests
streamlit run streamlit_app.py       # open http://localhost:8501
```

### Test output (`pytest -q`)
```
................                                                         [100%]
20 passed in 1.65s
```
The tests call `wildcat/metrics.py` directly, not the app. They cover:
- firm 2024 Ending AUM, Total Fees, Net Flows, Effective Fee Rate (45.5 bps, ICE 13 Checkpoint 2b), Fee Yield and Ending Clients
- the 2024 growth split (Market Change, Organic Growth; flows + market = change)
- a segment (UHNW) and a region (Northeast)
- a **trap test** (Ending AUM is not the ~$135B sum of the monthly balances)
- a **first-year test** (2020 LY, YoY, Market Change and Organic Growth are NaN, not 0)
- alpha excluding suspect returns
- rates recomputed from sums, not averaged
- negative Market Change in 2022
- `money()` formats, and the alpha thresholds
- review fixes: client-level alpha = monthly alpha, gap vs. firm under the same filters, decline titles, zero-change headline

## App check: reconciliation (2024, all tiers, all regions)

| On-screen number (Growth Overview) | App shows | Assignment 6 verified value (pandas) | Assignment 7 Power BI (Page 1 card) | Match |
|---|---|---|---|---|
| Ending AUM | $12.73B | 12,729,572,078.86 | 12,729,572,078.86 | ✅ |
| Net Flows | $77.5M | 77,513,055.26 | 77,513,055.26 | ✅ |
| Market Change | $2.01B | 2,007,087,286.60 | 2,007,087,286.60 | ✅ |

The full-precision values are asserted in `test_firm_2024_kpis` and `test_growth_split_2024`. Screenshots: `screenshots/`. The side-by-side Power BI vs. Streamlit image is `design/side_by_side_growth.png`.

## Claude Code review findings (whole `hw08/` folder)

**Prompt** (Claude Code in VS Code, run from `hw08/`, report only, no edits): review balances vs. flows, caching, empty states and deployment readiness, with file:line and severity. Claude Code built its own venv from `requirements.txt` (Streamlit 1.68, pandas 3.1, plotly 7.2): 16/16 tests passed, and all 4 pages ran under 7 filter combinations with no tracebacks. It confirmed that the KPI math, empty states and paths are correct. Its 11 findings and my decisions:

| # | Sev | Finding | Decision |
|---|---|---|---|
| 1 | High | Nothing for HW8 was committed yet (`hw08/`, root `.streamlit/` untracked; `.gitignore` change unstaged), so Community Cloud had nothing to deploy. | **Fix:** `git add .gitignore .streamlit hw08`, commit and push; then `git ls-files hw08/data/wildcat` lists all 6 CSVs (largest 16.9 MB, under GitHub's 100 MB limit). |
| 2 | Medium | `streamlit_app.py`: both cached loaders called `data.load_tables()`, so the ~35 MB of CSVs were parsed twice on a cold start. | **Fix:** one `@st.cache_data load_tables()`; `load_monthly()` and `load_clients()` build from it, so the CSVs are read once. |
| 3 | Medium | Growth Overview tier/region titles assumed growth. In 2022 (AUM fell) they said e.g. "Retail drove 3% of growth". | **Fix:** new `metrics.split_headline()` words the title for growth or decline ("UHNW lost the most (−$538.7M); market change of −$777.7M drove the decline"); `flow_share` is blank unless the segment grew. Tested in `test_split_headline_handles_decline`. |
| 4 | Medium | Gap vs. firm compared a *filtered* advisor (e.g. UHNW only) with the *unfiltered* firm, so with UHNW + 2022 all 25 advisors were flagged "Below firm". That measured client mix, not pricing. | **Fix:** the gap now uses the firm under the same filters. This reverses an earlier change Claude had made (see AI log). With UHNW + 2022, 1 advisor is flagged. Tested in `test_gap_vs_firm_uses_same_filters`. |
| 5 | Low | Two definitions of the gap (scorecard vs. page override); the About page documented only one. | **Fix:** one definition in `metrics.advisor_scorecard`; the page no longer overrides it; About page updated. |
| 6 | Low | "Exclude suspect returns" defaulted to on, so the Client Explorer showed 2,177 clients / $12.71B against 2,325 / $12.73B elsewhere, although the rule is that suspect rows count in AUM. | **Fix:** relabelled "Hide suspect-return clients", default off (now 2,325 / $12.73B); the help text explains that alpha always excludes them. |
| 7 | Low | Client Explorer alpha was computed inline on the page, outside the tested module. | **Fix:** `metrics.client_alpha()`; `test_client_alpha_reconciles_to_monthly` shows it equals the monthly-table alpha for Dec 2024. |
| 8 | Low | `active_alpha_ytd.fillna(0)` kept a missing alpha's AUM in the denominator (0 such rows today). | **Fix:** `alpha_num` and `alpha_den` both use rows with `is_return_suspect = 0` and a non-missing alpha. Values unchanged (firm 1.45%). |
| 9 | Low | AUM change of exactly 0 would print "New money drove nan%"; `flow_share` could be inf. | **Fix:** neutral "AUM was unchanged" headline; `flow_share` only when the segment grew. Tested in `test_headline_zero_change`. |
| 10 | Low | `numpy` is imported but not listed; versions are lower bounds only. | **Partly fixed:** added `numpy>=1.26`. **Won't add upper bounds:** the assignment asks for minimum versions, and Claude Code confirmed the current releases (pandas 3.1, plotly 7.2) pass all tests. |
| 11 | Low | README app URL is a placeholder. | **Fix after deploying:** paste the Community Cloud URL at the top. |

Earlier checks from the build session that the review did not need to repeat: stale `advisor_pick` / `cx_pick` values are reset when a filter removes that advisor or client. Transaction region comes from the fact row's advisor, so 2,410 post-departure transactions stay with the departed advisor's region. **Won't fix:** this is the Assignment 6/7 definition (see limitations).

## Known limitations
- Synthetic course data. Market Change is a residual (performance + dividends + fees + other cash effects), not a pure market return.
- 3,875 suspect-return snapshots are excluded from alpha but kept in AUM. 75 clients have no recorded risk profile ("Unknown").
- Year-over-year needs a prior year: 2020 shows *n/a* for YoY, Market Change and Organic Growth.
- The Client Explorer lists clients with a snapshot in the year's last month. Clients who left during the year are not listed, which is consistent with Ending AUM.
- Region = the advisor's region on each fact row, so post-departure transactions stay with the departed advisor's region.
- Community Cloud apps sleep when idle. The first visit can take about 30 s to wake.
