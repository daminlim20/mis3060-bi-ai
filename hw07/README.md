# HW7 — Where Did 2024 Growth Come From? A Two-Page Wildcat Dashboard

## Structure
```
hw07/
├── README.md
├── design_plan.md
├── design/                    # wireframes
│   └── prototypes/            # Claude Desktop visual prototypes
├── scripts/
│   ├── 00_make_extract.py     # builds data/growth_extract.csv with pandas
│   └── 01_reconcile_kpis.py   # reconciles Power BI values to pandas
├── data/
│   ├── growth_extract.csv     # year × client tier × region (75 rows)
│   └── README.md              # balance vs. flow labels for each column
├── dashboard/                 # hw07.pbix, page1.png, page2.png
├── reports/                   # powerbi_values.csv, kpi_reconciliation.csv
├── claude/                    # design_critique.md, before.png, after.png
└── executive_summary.md
```

## How to run
From the `hw07/` folder, with the repo `.venv` active:
```bash
python scripts/00_make_extract.py            # default: ../hw04/data/clean
python scripts/00_make_extract.py --data "<folder with the clean Wildcat CSVs>"
```
Output: `data/growth_extract.csv` (75 rows). It prints firm-level totals by year; 2024 Ending AUM = $12,729,572,078.86 and 2023 = $10,644,971,737.00, matching HW6.

## Claude Code review — `scripts/00_make_extract.py`
Claude Code (VS Code) imported the script, rebuilt the extract and checked it against the source CSVs and the HW6 measure definitions. It reproduced the committed `data/growth_extract.csv` exactly: 75 rows, matching to the cent. **No bugs that change any number.**

**Rules checked (all correct):**

| Rule | Claude Code's finding |
|---|---|
| Region from the fact row's `advisor_id` | Correct. No client switches advisor in the snapshot data, so the fact path and the `dim_client` path give the same region. |
| Tier from `fact[client_id]` | Correct. `validate="many_to_one"` plus the row-count and missing-value check guard the join. |
| `ending_aum` = December snapshot | Correct. Every year has 12 monthly snapshots. A true LASTNONBLANK version (last date with data per year/tier/region) gives the same result in all 75 segments. |
| `ending_aum_ly` | Correct. Shifts the same segment's balance forward one year. |
| `net_flows` | Correct. Matches the HW6 `Net Flows` definition (Deposit − Withdrawal, amounts stored positive). Transactions run 2020-01-01 to 2024-12-30, so none fall outside the five years. |
| 75-row grid | Correct: 5 years × 3 tiers × 5 regions. |

**Flagged items and what I did:**

| # | Finding | Severity | Action |
|---|---|---|---|
| 1 | **2020 Market Change will not match Power BI.** The script leaves 2020 blank (as the assignment requires), but in DAX `[Ending AUM] - [Ending AUM LY] - [Net Flows]` treats the blank LY value as 0, so 2020 Market Change shows roughly the whole 2020 ending balance minus flows. The docstring's "(= [Market Change])" holds only for 2021–2024. Suggested fix: guard the measure with `IF ( ISBLANK ( [Ending AUM LY] ), BLANK (), … )`, and state in the data README that blank 2020 is deliberate. | Medium | **Accepted.** `Market Change` in Power BI is written as `IF ( ISBLANK ( [Ending AUM LY] ), BLANK (), [Ending AUM] - [Ending AUM LY] - [Net Flows] )`, so 2020 is blank in both Power BI and the extract. Added a "Blank 2020 is intentional" note to `data/README.md` and to the script docstring. |
| 2 | **December filter vs. LASTNONBLANK.** They agree on this data, but if a segment had no December rows or the last year were incomplete, the script would silently give a blank or drop the year, while Power BI would fall back to the last month with data. The `nunique` check would not catch it. Suggested: assert that every year has December data for all segments. Optional. | Low | **Accepted.** Added a check after the grid merge: the script now stops with an error if any year has no December snapshot or any of the 75 segments has no December balance. Re-ran: still 75 rows, output unchanged. |
| 3a | Setting 2020 `ending_aum_ly` to blank is redundant (the merge already leaves it blank). Harmless; it makes the intent clear. | Minor | **Rejected.** Kept the line on purpose: it documents that the first year is blank by design, even if the merge logic changes later. |
| 3b | `DataFrame.map` needs pandas ≥ 2.1; on an older install use `applymap`. | Minor | **Rejected.** The script runs in VS Code with the repo `.venv` (pandas 2.1+), where `.map` works; it does not run in Apporto. `applymap` is deprecated in current pandas. |

## Reconciliation — `scripts/01_reconcile_kpis.py`
```bash
python scripts/01_reconcile_kpis.py --data "<folder with the clean Wildcat CSVs>"
```
Extends the HW6 script. For 2024 it reconciles: every Page 1 card at firm level (Ending AUM, AUM YoY %, Net Flows, Market Change, Organic Growth Rate); Net Flows and Market Change for each tier and each region; the Page 2 cards for **UHNW**. Same columns and tolerance as HW6 (0.01 for currency and bps, 0.0001 for ratios, exact for counts and text).
**Fix from the HW6 Claude Code review applied:** the join to `powerbi_values.csv` is now an **outer** join, so a value missing on either side counts as a failure instead of being silently dropped.

`reports/powerbi_values.csv` was read from the Power BI cards and from a table visual (tier × Net Flows/Market Change, region × Net Flows/Market Change) with year = 2024.

**Result: 27 of 27 values match** (`reports/kpi_reconciliation.csv`): 5 firm-level Page 1 cards, Net Flows and Market Change for 3 tiers and 5 regions, and 6 Page 2 cards for UHNW. Percentages were read at displayed precision (AUM YoY % 0.1958, Organic Growth Rate 0.73%, alpha 1.41%), which is inside the 0.0001 tolerance.

## Claude Code review — `scripts/01_reconcile_kpis.py`
*(paste Claude Code's findings here and what you changed)*

## Extract check
The 2024 rows of `data/growth_extract.csv` were summed to tier (3) and to region (5) and compared with the Net Flows and Market Change rows of `kpi_reconciliation.csv` (`reports/extract_check.csv`).
**Result: 16 of 16 match** (largest difference < $0.01). The extract and the reconciliation agree, so the prototypes were built on the same numbers as the dashboard.

## Filter audit

**Report level (all pages):** none.

**Page 1 — Growth Drivers**
| Object | Filter / interaction | Changes a number silently? |
|---|---|---|
| Year slicer `dim_date[year]` | Single select, saved = 2024; (Blank) hidden with a visual-level filter on the slicer only | No — visible on the page; the blank year has no fact rows |
| Region slicer (if used) | `dim_advisor[region]`, all selected | No — visible on the page |
| Cards, firm split, tier and region bars | No visual-level filters beyond the fields on the visual | No |
| Edited interactions | Default (cross-highlight) unless changed; any change is listed here | No |
| Page-level filters | None | — |

**Page 2 — Segment Detail**
| Object | Filter / interaction | Changes a number silently? |
|---|---|---|
| Drill-through filter | `dim_client[client_tier]`, Keep all filters = On (year and region carry over) | No — shown in the dynamic subtitle / back button context |
| Top 10 table | Visual-level **Top N = 10** of client by `[Ending AUM]` | No — the title says "Top 10 clients" |
| Cards | No visual-level filters | No |

## Submission notes
- Prototype images were generated with Claude from `data/growth_extract.csv` (`design/prototypes/`).
- If `dashboard/hw07.pbix` exceeds 100 MB it is uploaded to Brightspace instead.
