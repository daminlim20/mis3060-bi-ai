# Design Critique with Claude

**Input given to Claude:** the Page 1 and Page 2 layouts as built (and the `dashboard/page1.png`, `dashboard/page2.png` screenshots), the audience (Wildcat's managing director) and the question ("Where did 2024 growth come from — markets or new money — and which client segments and regions drove it?"). Asked for a critique against the Week 11 checklist and the top three changes.

## Suggestions and decisions

| # | Claude's suggestion | Decision | Reason |
|---|---|---|---|
| 1 | Show card values in $M/$bn with 1 decimal instead of full cents (e.g. 2,007,087,286.60 → $2.01bn) | **Accept (not yet applied)** | The director needs magnitude in 10 seconds; cents add noise. Reconciliation still uses exact values from DAX. |
| 2 | Sort the tier and region bars by total AUM change, descending | **Accept** | Week 11: sort to make ranking obvious; UHNW and Northeast should be read first. |
| 3 | Use one accent colour: Net Flows navy, Market Change grey | **Accept** | The question is about new money; one accent draws the eye there and reads in grayscale. |
| 4 | Replace generic chart titles ("Net Flows and Market Change by client_tier") with insight titles | **Adapt** | Used insight titles on the charts, but kept the field names in the axis labels so the reader knows the dimension. |
| 5 | Make the year slicer single-select and hide (Blank) | **Accept** | Year-over-year measures only make sense for one year; (Blank) has no data. |
| 6 | Add a pie chart of AUM by tier | **Reject** | Composition of a balance is not the question, and a pie with a 76% slice adds nothing the bars don't show. |

## Claude claim that was wrong
Claude stated that the 2024 AUM-Weighted Alpha card "should read 1.47%", based on the `hw04/data/clean` CSVs. The card shows **1.45%**, which matches the HW6 reconciliation of the same Power BI model: the difference comes from which copy of the clean CSVs the model was built from, not from the measure. Claude also said new money was "3–4% of growth in every region"; it is 2.7–4.4%.

## Before / after (suggestion 1)

| Before |
|---|
| ![before](before.png) |

**After: not completed before the deadline.** The KPI "cards" on the page are table visuals: the new Card visual rendered blank in Apporto's Power BI, so the boxes were switched to tables during testing. Applying "Display units = Billions" to a table needs Format → Specific column → Values, or a custom format string on the measure (`$#,0.00,,,"bn"`). Neither was finished in time, so `after.png` is not included.
