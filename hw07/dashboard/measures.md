# HW7 Measures — add to ICE12.pbix

Put every measure in the measures table (e.g. `_Measures`). **Keep the names exactly as written**: the reconciliation script matches on them.
Create each one with **Modeling → New measure**, paste, press Enter, then set the format shown.

## 0. Base measures (from HW6/ICE12 — add any that are missing)

| Measure | DAX | Format |
|---|---|---|
| Total Fees | `SUM ( fact_fees[amount] )` | Currency, 0 dp |
| Net Flows | `CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Deposit" ) - CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Withdrawal" )` | Currency, 0 dp |
| Ending AUM | `CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ), LASTNONBLANK ( dim_date[date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) ) )` | Currency, 0 dp |
| Ending AUM LY | `CALCULATE ( [Ending AUM], SAMEPERIODLASTYEAR ( dim_date[date] ) )` | Currency, 0 dp |
| AUM YoY % | `DIVIDE ( [Ending AUM] - [Ending AUM LY], [Ending AUM LY] )` | %, 1 dp |
| Ending Clients | `CALCULATE ( DISTINCTCOUNT ( fact_portfolio_snapshot[client_id] ), LASTNONBLANK ( dim_date[date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) ) )` | Whole number |
| Avg AUM per Client | `DIVIDE ( [Ending AUM], [Ending Clients] )` | Currency, 0 dp |
| Fee Yield (bps) | `DIVIDE ( [Total Fees] * 12 * 10000, SUM ( fact_portfolio_snapshot[aum] ) )` | Decimal, 1 dp |
| Organic Growth Rate | `DIVIDE ( [Net Flows], [Ending AUM LY] )` | %, 2 dp |
| AUM-Weighted Alpha | `CALCULATE ( DIVIDE ( SUMX ( fact_portfolio_snapshot, fact_portfolio_snapshot[aum] * fact_portfolio_snapshot[active_alpha_ytd] ), SUM ( fact_portfolio_snapshot[aum] ) ), LASTNONBLANK ( dim_date[date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) ), fact_portfolio_snapshot[is_return_suspect] <> 1 )` | %, 2 dp |
| Alpha Signal | `SWITCH ( TRUE (), ISBLANK ( [AUM-Weighted Alpha] ), BLANK (), [AUM-Weighted Alpha] >= 0.02, "Outperforming", [AUM-Weighted Alpha] <= -0.02, "Lagging", "In line" )` | Text |
| Top 10 Client Share | `DIVIDE ( CALCULATE ( [Ending AUM], TOPN ( 10, VALUES ( dim_client[client_id] ), [Ending AUM] ) ), [Ending AUM] )` | %, 2 dp |

> If ICE12's `fact_portfolio_snapshot` has no `is_return_suspect` column, check which CSV folder ICE12 was built from (the HW6 README notes the older export lacks it).

## 1. New measures for HW7

```DAX
Market Change =
IF (
    ISBLANK ( [Ending AUM LY] ),
    BLANK (),
    [Ending AUM] - [Ending AUM LY] - [Net Flows]
)
-- Currency, 0 dp. Guarded so the first year is blank (Claude Code review #1).

AUM Change =
IF ( ISBLANK ( [Ending AUM LY] ), BLANK (), [Ending AUM] - [Ending AUM LY] )
-- Currency, 0 dp. Used to sort the bar charts.

Flow Share of Growth =
DIVIDE ( [Net Flows], [AUM Change] )
-- %, 1 dp. Tooltip: share of growth from new money.
```

## 2. Waterfall helper (Modeling → **New table**)

```DAX
Bridge =
DATATABLE (
    "Step", STRING,
    "Order", INTEGER,
    { { "Net Flows", 1 }, { "Market Change", 2 } }
)
```
Select `Bridge[Step]` → Column tools → **Sort by column** → `Order`. Do **not** create a relationship.

```DAX
Bridge Value =
SWITCH (
    SELECTEDVALUE ( Bridge[Step] ),
    "Net Flows", [Net Flows],
    "Market Change", [Market Change]
)
-- Currency, 0 dp
```

## 3. Dynamic insight title (Claude-assisted formatting measure — Part B / design plan §6)

```DAX
Page1 Title =
VAR yr   = SELECTEDVALUE ( dim_date[year] )
VAR chg  = [AUM Change]
VAR mkt  = [Market Change]
VAR nf   = [Net Flows]
VAR mktShare = DIVIDE ( mkt, chg )
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( yr ), "Select one year",
        ISBLANK ( chg ), "No prior year to compare for " & yr,
        chg >= 0 && mktShare >= 0.5,
            "Markets drove " & FORMAT ( mktShare, "0%" ) & " of " & yr
                & " AUM growth; new money added only " & FORMAT ( DIVIDE ( nf, 1e6 ), "$#,0" ) & "M",
        chg >= 0,
            "New money drove " & FORMAT ( 1 - mktShare, "0%" ) & " of " & yr & " AUM growth",
        "AUM fell " & FORMAT ( DIVIDE ( -chg, 1e6 ), "$#,0" ) & "M in " & yr
            & ": markets " & FORMAT ( DIVIDE ( mkt, 1e6 ), "$#,0;-$#,0" ) & "M, new money "
            & FORMAT ( DIVIDE ( nf, 1e6 ), "+$#,0;-$#,0" ) & "M"
    )
```
2024 result: *"Markets drove 96% of 2024 AUM growth; new money added only $78M"*.

Optional second formatting measure (Page 2 table, font colour → **Field value**):
```DAX
Alpha Color =
SWITCH (
    TRUE (),
    ISBLANK ( [AUM-Weighted Alpha] ), BLANK (),
    [AUM-Weighted Alpha] >= 0.02, "#1B7F3B",
    [AUM-Weighted Alpha] <= -0.02, "#B3261E",
    "#33414C"
)
```

## 4. Dynamic alt text (Format → General → Alt text → **fx** → Field value)

```DAX
Alt Ending AUM =
"Card: Ending AUM " & FORMAT ( [Ending AUM], "$#,0" ) & " at December " & SELECTEDVALUE ( dim_date[year] )
    & ", " & FORMAT ( [AUM YoY %], "+0.0%;-0.0%" ) & " versus a year earlier."

Alt Net Flows =
"Card: Net Flows " & FORMAT ( [Net Flows], "$#,0" ) & " in " & SELECTEDVALUE ( dim_date[year] )
    & " (deposits minus withdrawals)."

Alt Market Change =
"Card: Market Change " & FORMAT ( [Market Change], "$#,0;-$#,0" ) & " in " & SELECTEDVALUE ( dim_date[year] )
    & ", the AUM change not explained by net new money."

Alt Organic Growth =
"Card: Organic Growth Rate " & FORMAT ( [Organic Growth Rate], "0.00%" ) & ", net flows as a share of last year's ending AUM."

Alt Waterfall =
"Waterfall: " & SELECTEDVALUE ( dim_date[year] ) & " AUM change of " & FORMAT ( DIVIDE ( [AUM Change], 1e6 ), "$#,0.0" )
    & "M, made of net flows " & FORMAT ( DIVIDE ( [Net Flows], 1e6 ), "$#,0.0" ) & "M and market change "
    & FORMAT ( DIVIDE ( [Market Change], 1e6 ), "$#,0.0;-$#,0.0" ) & "M."

Alt Tier Bars =
"Stacked bar of AUM change by client tier, largest first: "
    & CONCATENATEX (
        VALUES ( dim_client[client_tier] ),
        dim_client[client_tier] & " " & FORMAT ( DIVIDE ( [AUM Change], 1e6 ), "$#,0.0" ) & "M ("
            & FORMAT ( [Flow Share of Growth], "0.0%" ) & " from net flows)",
        "; ", [AUM Change], DESC
    ) & "."

Alt Region Bars =
"Stacked bar of AUM change by advisor region, largest first: "
    & CONCATENATEX (
        VALUES ( dim_advisor[region] ),
        dim_advisor[region] & " " & FORMAT ( DIVIDE ( [AUM Change], 1e6 ), "$#,0.0" ) & "M ("
            & FORMAT ( [Flow Share of Growth], "0.0%" ) & " from net flows)",
        "; ", [AUM Change], DESC
    ) & "."
```

## 5. Page 2 measures

```DAX
Page2 Subtitle =
SELECTEDVALUE ( dim_client[client_tier], "All tiers" ) & " clients · "
    & SELECTEDVALUE ( dim_date[year], "all years" ) & " · "
    & IF (
        ISFILTERED ( dim_advisor[region] ),
        CONCATENATEX ( VALUES ( dim_advisor[region] ), dim_advisor[region], ", " ),
        "all regions"
    )

Alt Segment Cards =
SELECTEDVALUE ( dim_client[client_tier] ) & " segment, " & SELECTEDVALUE ( dim_date[year] ) & ": Ending AUM "
    & FORMAT ( [Ending AUM], "$#,0" ) & ", " & FORMAT ( [Ending Clients], "#,0" ) & " clients, average "
    & FORMAT ( [Avg AUM per Client], "$#,0" ) & " per client, fee yield " & FORMAT ( [Fee Yield (bps)], "0.0" )
    & " bps, AUM-weighted alpha " & FORMAT ( [AUM-Weighted Alpha], "0.00%" ) & " (" & [Alpha Signal] & ")."

Alt Segment Trend =
"Line chart of monthly Ending AUM for " & SELECTEDVALUE ( dim_client[client_tier] ) & " clients in "
    & SELECTEDVALUE ( dim_date[year] ) & " versus the prior year; December balance "
    & FORMAT ( [Ending AUM], "$#,0" ) & ", " & FORMAT ( [AUM YoY %], "+0.0%;-0.0%" ) & " year over year."

Alt Top10 =
"Table of the 10 largest " & SELECTEDVALUE ( dim_client[client_tier] ) & " clients by Ending AUM; together they hold "
    & FORMAT ( [Top 10 Client Share], "0.0%" ) & " of the segment's AUM."
```
