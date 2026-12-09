# AI Use Log: HW8

Tools: Claude (desktop app, with access to my repo folder) for drafting and building; Claude Code for the review.
Workflow: **describe → run → check → understand → save**, using the five-part prompt recipe.

---

### Prompt 1: build the app from the assignment (Claude, desktop)
**Prompt (summary):** *Who I am:* MIS3060 student. *Goal:* complete HW8 step by step. *Data:* my repo, including hw04 clean CSVs and HW6/HW7 measures and reconciliation files. *Rules:* the assignment's balance/flow rules. *How to work:* compute what you can, keep a checklist, don't modify files without asking.
**What I used:** the `wildcat/` package split (data / metrics / ui), the 4 pages, the test file.
**What I changed:**
- Asked Claude where its Effective Fee Rate formula came from, then gave it my ICE 13 project (`ice13_cont-main.zip`). Replaced Claude's formula with the ICE 13 one and switched the data to the ICE 13 course CSVs (see the errors below).
- Prompt 2 changed what Claude used as the "truth": every value is recomputed from the CSVs.
**Errors Claude made, caught by checks:**
1. **Invented KPI definition.** With no ICE 13 code in my repo, Claude defined Effective Fee Rate as fees × 10,000 ÷ Ending AUM (**38.3 bps**) and wrote a test that asserted its own number. When I asked where the formula came from, Claude said it had chosen it. Comparing with ICE 13 `wildcat_data.py` showed the course definition is fees × 12 × 10,000 ÷ sum of `aum_basis` (**45.5 bps**, the `check_data.py` value). Fixed in `metrics.py` (`fee_basis` added to `build_monthly`), and the test now asserts 45.532. Lesson: a test written from the same assumption as the code cannot catch that assumption.
2. **Wrong data copy.** Claude first rejected `ice13_2/data/wildcat` because it has no `is_return_suspect` column, and used my HW4 clean output instead. A column-by-column comparison with the ICE 13 course CSVs showed identical AUM, fees and flows, but 2,400 different `is_return_suspect` flags (1,475 vs. 3,875 suspect rows). That moves firm alpha from 1.45% to 1.47%. Switched to the course CSVs. Firm alpha is now 1.45%, matching HW6, and the About summary was corrected.

### Prompt 2: don't trust HW6/HW7 blindly (Claude, desktop)
**Prompt:** "hw 6-7 were incomplete so don't rely too much on them", with a screenshot of the grader's feedback.
**What I used:** every expected value in the tests is recomputed from the raw CSVs. HW6/HW7 values are used only as a cross-check. The HW7 feedback items (YoY on the KPI card, insight titles instead of default titles, more than one slicer, no "(Blank)" year, client names in the top 10, dynamic subtitle) became design changes, listed in `spec.md` §2.
**Error caught:** the HW6 `AUM-Weighted Alpha` DAX passed `fact_portfolio_snapshot[is_return_suspect]` as a filter instead of `= 0`, which keeps the suspect rows rather than excluding them. `test_alpha_excludes_suspect_returns` now asserts that the alpha denominator is smaller than total AUM, and checks the UHNW and firm values.

### Prompt 3: advisor flag threshold (Claude, desktop)
**Prompt:** "Add a gap-vs-firm flag to the advisor scorecard."
**What I changed:** I kept the ±3 bps threshold. A flag that never fires tells the MD nothing.
**Error caught:** Claude's first threshold (5 bps below the firm) **flagged no advisors**. Checking the 2024 distribution showed gaps from −3.5 to +8.1 bps, so the flag was useless. Changed to ±3 bps ("Below firm" / "In line" / "Above firm"): 1 advisor is below and 3 are above.

### Prompt 4: screenshot check of the pages (Claude, desktop)
**Prompt:** "Run the app and screenshot each page with the 2024 defaults."
**What I changed:** moved the legends, shortened the region title, put the alpha signal in the metric label instead of a delta badge, and replaced the cut-off "Tier · risk" card with "Alpha YTD".
**Error caught:** in the screenshots, the tier/region chart legends overlapped the titles and the region title was cut off. Fixed by moving the legend under the chart and shortening the title. Also, the `st.metric(delta_arrow=…)` argument Claude used needs a newer Streamlit than the `>=1.50` minimum in `requirements.txt`, so it was removed.

### Prompt 5: audited summary (Claude, desktop)
**Prompt:** "Using only these verified 2024 numbers [Ending AUM, YoY, Net Flows, Market Change, Organic Growth, tier and region split, fees, fee yield, alpha], write a 120–150-word summary for the managing director."
**What I used / changed:** the summary on the About page (135 words). Every number was checked against a metric function and a test (audit table on the About page), e.g. 96% = 2,007.1 ÷ 2,084.6.

### Claude Code review (Part F.2)
Run in VS Code from `hw08/`:
> "Review this hw08 Streamlit app for: balances vs. flows correctness, caching, empty states, and deployment readiness for Streamlit Community Cloud. List findings with severity."

Claude Code reported 11 findings (1 High, 3 Medium, 7 Low). The full table with decisions is in `README.md`: 9 fixed, 1 partly fixed (numpy added, no upper version bounds), and 1 to do after deploying (the URL).
**What I used:** all code fixes; 4 new tests (now 20).
**Error caught by the review:** during the build, Claude "fixed" Gap vs. firm to compare every advisor with the *unfiltered* firm, and listed that as a fix in the README. Claude Code's review ran UHNW + 2022 and showed it flagged **all 25 advisors** "Below firm", because UHNW clients simply pay lower fees (about 36 vs. 44 bps). The change measured client mix, not pricing. Reversed: the gap now uses the firm under the same filters, with one definition in `metrics.py` and a test. Lesson: check a "fix" under a non-default filter, not only the 2024 defaults.
