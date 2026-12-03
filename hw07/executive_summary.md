# Executive Summary — Where Did 2024 Growth Come From?

In 2024 Wildcat Capital's AUM rose **$2.08B (+19.6%)** to **$12.73B**. Almost all of that came from markets, not new money. Net flows were **$77.5M**, an organic growth rate of just **0.73%**, while Market Change was **$2.01B**, about **96%** of the increase.

UHNW clients drove most of the dollar growth: **$1.57B** of market change against only **$8.1M** of net new money. Retail is the exception. It brought in **$44.2M** of net flows, more than half of its growth, but it holds only about 4% of AUM. HNW added **$25.2M** of new money.

By region, the Northeast (**$703M** market change, **$32.2M** flows) and Mid-Atlantic (**$599M**, **$22.2M**) contributed the most. In every region, new money was under 5% of growth.

The implication is that 2024 growth depends on the market. In 2022, when markets fell, AUM dropped **$702M** despite positive flows. Winning new assets from UHNW and HNW clients is the lever Wildcat controls.

**Limitation:** Market Change is a residual. It includes investment returns plus fees, dividends and other cash effects, so it is not pure market performance. AUM is the December month-start snapshot.

## Audit table

| # | Number / claim in the summary | Measure | Reconciliation row (`reports/kpi_reconciliation.csv`) | Status |
|---|---|---|---|---|
| 1 | AUM rose $2.08B | `[Ending AUM]` − `[Ending AUM LY]` | Ending AUM, 2024 ($12,729,572,078.86); Ending AUM LY = $10,644,971,737.00 (card, `data/growth_extract.csv`) | correct |
| 2 | +19.6% | `[AUM YoY %]` | AUM YoY %, 2024 (0.1958) | correct |
| 3 | $12.73B | `[Ending AUM]` | Ending AUM, 2024 | correct |
| 4 | Net flows $77.5M | `[Net Flows]` | Net Flows, 2024 (77,513,055.26) | correct |
| 5 | Organic growth 0.73% | `[Organic Growth Rate]` | Organic Growth Rate, 2024 (0.00728) | correct |
| 6 | Market Change $2.01B, ~96% of increase | `[Market Change]`, `[Flow Share of Growth]` | Market Change, 2024 (2,007,087,286.60); 2,007.1 / 2,084.6 = 96.3% | correct |
| 7 | UHNW: $1.57B market, $8.1M flows | `[Market Change]`, `[Net Flows]` by tier | Market Change / Net Flows, UHNW 2024 | correct |
| 8 | Retail $44.2M flows, more than half of growth | `[Net Flows]`, `[Flow Share of Growth]` | Net Flows, Retail 2024 (44,184,047.61); 44.2 / 85.7 = 51.6% | correct |
| 9 | Retail ≈ 4% of AUM | `[Ending AUM]` by tier | Extract 2024: 533.5 / 12,729.6 = 4.2% (HW6 tier reconciliation) | correct |
| 10 | HNW $25.2M | `[Net Flows]` | Net Flows, HNW 2024 | correct |
| 11 | Northeast $703M / $32.2M; Mid-Atlantic $599M / $22.2M | `[Market Change]`, `[Net Flows]` by region | Northeast 2024, Mid-Atlantic 2024 rows | correct |
| 12 | New money under 5% of growth in every region | `[Flow Share of Growth]` | Region rows: 2.7% (West) to 4.4% (Northeast) | **corrected** — Claude's draft said "3–4%" |
| 13 | 2022 AUM dropped $702M | `[AUM Change]` | `data/growth_extract.csv` 2022 (9,308.2 − 10,010.3) — HW6 reconciled Ending AUM by year | correct |
| 14 | Limitation sentence | `[Market Change]` definition | Caveat on Page 1 | stated |
