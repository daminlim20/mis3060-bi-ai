# HW7 Design Plan — Where Did 2024 Growth Come From?

## 1. Audience and question

- **Audience:** Wildcat Capital's managing director, who knows the business and has about a minute for this report.
- **Question:** *Where did 2024 AUM growth come from — markets or new money — and which client segments and regions drove it?*
- **What the reader must conclude in 10 seconds:** AUM grew about $2.1B (+19.6%) in 2024, and **about 96% of it was market change, not new money**. Net flows were only $78M. UHNW clients drove most of the dollar growth. Retail is the only tier where new money was a large share of growth, and it holds about 4% of AUM.

## 2. Wireframes

Both wireframes are in `design/`. Each box lists the visual, its fields or measures, and the question it answers.

| Page | File |
|---|---|
| Page 1 — Growth Drivers | ![Page 1 wireframe](design/wireframe_page1.png) |
| Page 2 — Segment Detail (drill-through) | ![Page 2 wireframe](design/wireframe_page2.png) |

**Page 1 — Growth Drivers**

| ID | Visual | Fields / measures | Question it answers |
|---|---|---|---|
| T | Dynamic insight title | `[Page1 Title]` (text measure) | What is the one-line answer? |
| S1 | Slicer | `dim_date[year]`, single select, saved with 2024 | Which year? |
| S2 | Slicer | `dim_advisor[region]`, multi-select dropdown | Which regions? |
| C1 | Card | `[Ending AUM]`, reference label `[AUM YoY %]` | How big is the book now, and how fast did it grow? |
| C2 | Card | `[Net Flows]` | How much new money came in? |
| C3 | Card | `[Market Change]` | How much growth was not new money? |
| C4 | Card | `[Organic Growth Rate]` | New money as a % of last year's AUM |
| V1 | Waterfall | `Bridge[Step]` (Net Flows, Market Change) × `[Bridge Value]`; total = AUM change | Markets or new money? |
| V2 | Stacked bar (horizontal) | Axis `dim_client[client_tier]`; values `[Net Flows]`, `[Market Change]`; tooltip `[Flow Share of Growth]` | Which tiers drove growth, and how? |
| V3 | Stacked bar (horizontal) | Axis `dim_advisor[region]`; same values and tooltip | Which regions drove growth? |
| N | Text box | Market Change caveat + footnote | How should I read Market Change? |

**Page 2 — Segment Detail** (drill-through target; hidden from the page tabs)

| ID | Visual | Fields / measures | Question it answers |
|---|---|---|---|
| B | Back button | Built-in back action | Return to Page 1 |
| T | Title + dynamic subtitle | `[Page2 Subtitle]` (SELECTEDVALUE of tier, year, region) | Which segment and year am I looking at? |
| C1–C5 | Cards | `[Ending AUM]`, `[Ending Clients]`, `[Avg AUM per Client]`, `[Fee Yield (bps)]`, `[AUM-Weighted Alpha]` with `[Alpha Signal]` | How big, how many clients, how profitable, how well invested? |
| V1 | Line chart | X: month; Y: `[Ending AUM]` (solid) vs `[Ending AUM LY]` (dashed grey) | How did the segment's AUM move through the year, compared with last year? |
| V2 | Table | Client, region, `[Ending AUM]`, `[AUM YoY %]`, `[AUM-Weighted Alpha]`, `[Alpha Signal]`; Top N = 10 by `[Ending AUM]`; data bars and font colour | Who are the biggest clients, and are they doing well? |

**Helper objects for the waterfall and tooltips** (added to the ICE12 model):
```DAX
Bridge = DATATABLE ( "Step", STRING, "Order", INTEGER, { { "Net Flows", 1 }, { "Market Change", 2 } } )

Bridge Value =
SWITCH ( SELECTEDVALUE ( Bridge[Step] ),
    "Net Flows", [Net Flows],
    "Market Change", [Market Change] )

Flow Share of Growth = DIVIDE ( [Net Flows], [Ending AUM] - [Ending AUM LY] )
```
`Bridge` is a disconnected table, so it doesn't filter anything. Sort `Step` by `Order`.

## 3. Visual choices (Week 11 framework)

| Visual | Data types | No. of measures | Analysis type | Why this visual |
|---|---|---|---|---|
| C1–C4 KPI cards | 4 single numbers, no dimension | 1 each (C1 adds a comparison) | Single value / status | The headline numbers should be readable in under 10 seconds. C1's YoY reference label gives context without another visual. |
| V1 Waterfall | 1 small categorical (2 steps) + a total | 1 (`[Bridge Value]`) | Composition of a change | A waterfall is built to show how parts add up to a change. The reader sees $78M + $2,007M = $2,085M. It starts at zero, so the bar lengths compare honestly. I show only the change, not the $10.6B starting balance; otherwise the net-flows bar would be invisible. |
| V2 Stacked bar by tier | 1 categorical (3 tiers) | 2 additive flows | Comparison + composition | The bar length is each tier's total growth, which answers "who drove it". The two segments show "how". Horizontal bars keep labels readable. Sorted by total change, and the axis starts at 0. |
| V3 Stacked bar by region | 1 categorical (5 regions) | 2 additive flows | Comparison + composition | Same encoding as V2, so the reader learns it once. Five regions is too many for a pie chart, and a 100% bar would hide size. |
| P2 cards | Single numbers | 1 each (Alpha + label) | Status | A profile of the segment at a glance. |
| P2 Line chart | Time (12 months) + quantity | 2 (this year vs last year) | Trend | Lines are the standard choice for continuous time. The LY line gives a baseline. AUM is a balance, so it is shown per month and never summed. |
| P2 Table | Categorical (client) with several measures | 4 + a label | Ranking / lookup | The director needs names and exact values, which only a table gives. Top N = 10 with data bars adds a visual ranking. |

**Principles applied throughout**

- **Sorting:** bars are sorted by total AUM change, descending, and the table by Ending AUM.
- **One accent:** Net Flows (the thing the director asked about) is the only accent colour, Wildcat navy `#0B3D91`. Market Change is a neutral grey `#A6ADB4`.
- **Bars from zero:** every bar axis starts at 0.
- **Accessible colour:** the navy and grey pair differs in lightness, not only hue, so it reads in grayscale and for colour-blind viewers. Data labels are on, so colour is never the only cue.
- **Insight titles:** each visual title states the finding, not the field names (for example, "UHNW drove 76% of growth — almost all from markets").
- **No 3D and no gauges.**

## 4. Interaction plan

| Element | Setting | Reason |
|---|---|---|
| S1 `dim_date[year]` | Single select, saved with 2024; synced to Page 2 | Year-over-year measures only make sense for one year. |
| S2 `dim_advisor[region]` | Multi-select; synced to Page 2 | Lets the director focus on one region; Page 2 keeps it. |
| Edited interactions | V2 ↔ V3: **Filter** (not Highlight). V2/V3 → C1–C4, V1 and the title: **None**. | Highlighting a stacked bar shows hard-to-read partial bars, so filtering is clearer. The cards, waterfall and title always show the slicer selection, so the headline numbers never change silently after a click. This is listed in the filter audit. |
| Drill-through | Page 2, drill-through field `dim_client[client_tier]`, **Keep all filters = On**. Start: right-click a tier bar in V2 → *Drill through → Segment Detail*. | Carries the year and region slicers into the segment view. Optional: add `dim_advisor[region]` as a second drill-through field. |
| Back button | Top-left of Page 2 | Required way back to Page 1. |
| Tooltip | Default tooltip on V2 and V3 adds `[Flow Share of Growth]` | Shows "% of growth from new money" (e.g. Retail 52%, UHNW 0.5%) without another visual. |

## 5. Prototype with Claude

**Extract:** `scripts/00_make_extract.py` → `data/growth_extract.csv` (75 rows: 5 years × 3 tiers × 5 regions), documented in `data/README.md`. It reconciles to HW6: 2024 Ending AUM $12,729,572,078.86; 2023 $10,644,971,737.00; 2024 Net Flows $77,513,055.26. The Claude Code review is in `README.md`.

**2024 numbers the prototypes should show** (from the extract):

| Segment | AUM change | Net Flows | Market Change | % from new money |
|---|---:|---:|---:|---:|
| Firm | $2,084.6M | $77.5M | $2,007.1M | 3.7% |
| UHNW | $1,580.6M | | | 0.5% |
| HNW | $418.4M | | | 6.0% |
| Retail | $85.7M | | | 51.6% |

**Prototype options from Claude** (images in `design/prototypes/`, built from `growth_extract.csv` 2024 rows)

| Option | Image | Week 11 assessment |
|---|---|---|
| A — Waterfall | `design/prototypes/option_a_waterfall.png` | Composition of a change; 1 measure split into 2 steps + total. Best for the firm-level "markets or new money?" answer ($78M + $2,007M = $2,085M). Cannot show segments. |
| B — Stacked bar, absolute $ | `design/prototypes/option_b_stacked_bar.png` | Comparison + composition; 1 categorical × 2 additive flows. Bar length = who drove the dollars (UHNW, Northeast); segments = how. Starts at zero, sortable. |
| C — 100% stacked bar | `design/prototypes/option_c_100pct_stacked.png` | Part-to-whole only. Shows Retail's 51.6% from new money clearly, but hides size: Retail's $86M looks as big as UHNW's $1.58B. Misleading for "which segments drove growth". |

**Choice and reason:** A (or a firm-level stacked bar) for the firm split, and B for tier and region. B answers both halves of the question — size and source — with bars from zero. C is kept only as the tooltip idea (`Flow Share of Growth`).

**What Claude got wrong:**
- In its first summary Claude said new money was "3–4% of growth in every region". The extract shows 2.7% (West) to 4.4% (Northeast), so the correct statement is "under 5% in every region".
- Claude initially gave 1.45% (from HW6) and then 1.47% (from `hw04/data/clean`) as the expected 2024 AUM-Weighted Alpha. The Power BI card shows 1.45%: the right figure depends on which copy of the clean CSVs Power BI was built from. Balances (`ending_aum`) were never summed across years in any prototype; the data README labels them as balances to prevent that.

## 6. Claude-assisted formatting measure — dynamic insight title

**Claude's draft:** the `Page1 Title` measure in `dashboard/measures.md` (section 3): a SWITCH that returns "Markets drove X% of YYYY AUM growth; new money added only $NM" when market change is at least half of growth, a "New money drove…" title otherwise, and an "AUM fell…" title when the year's change is negative.

**Final DAX:** as drafted, except the AUM change is taken from the guarded `[AUM Change]` measure, so the first year (2020) returns "No prior year to compare" instead of a misleading title.

**What I changed and why:**
- Claude's first idea treated last year's blank AUM as 0; I used `[AUM Change]` (blank when `Ending AUM LY` is blank) so 2020 is not described as 100% growth — the same issue Claude Code flagged in the extract script.
- Added the negative branch so 2022 (AUM fell $702M) gets a true title instead of "Markets drove −110% of growth".
- 2024 output checked against the cards: "Markets drove 96% of 2024 AUM growth; new money added only $78M".
