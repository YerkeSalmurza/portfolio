# 📶 Subscriber Growth & Retention Dashboard

📊 **[Live Dashboard →](https://app.powerbi.com/view?r=eyJrIjoiYWE4MDVlOWUtMjViNy00YTM1LWI5MzMtYmE0NjI0ODQ0MDAxIiwidCI6IjFjYTAzN2MwLTdjOGUtNDM5MS05YThiLTM0ZDMxMzdmN2EwNyJ9)**

🔒 Synthetic dataset based on real business logic. DAX measures and data model available on GitHub.

**Stack:** `Power BI` `DAX` `Power Query` `Excel`

---

## 📌 About the Dashboard

A dashboard for a subscription business across US states and cities. It tracks new subscriptions sold (**Sales**), the share of them that become active (**Sales to Active, S2A**), **revenue**, **ARPU** (revenue per active subscriber), **survival** of monthly cohorts over 12 months and **LTV** for the first 3 months. Everything is shown as current year vs previous year (CY 2026 vs PY 2025), with State and City filters.

---

## 🎯 Goal

1. **Growth:** are we selling more subscriptions than last year, by day and by month?
2. **Quality of sales:** what share of sold subscriptions become active, and how much revenue each active subscriber brings?
3. **Retention:** how many subscribers of each monthly cohort are still active after 2, 3 … 12 months, and what a subscriber is worth in the first 3 months?

---

## 💼 Business Objective

Sales growth is worth little if new subscribers leave after a few months. The dashboard shows management **whether growth comes from more subscribers, from higher prices or from better retention**, and which cohorts, states or cities need a retention action.

---

## 📸 Pages

The header on every page holds the title, the `CY = Current Year 2026 vs PY = Previous Year 2025` label, **Daily / Monthly** toggle buttons and the State and City slicers.

### 1. Daily
Month slicer. Four KPI cards (Sales, Sales to Active %, Revenue, ARPU) with YoY change in green / red, and four line charts by day of month, CY vs PY.

![Daily](screenshots/01_daily.png)

### 2. Monthly
Six KPI cards (Sales, Sales to Active %, Revenue, ARPU, Survival 3m %, LTV 3m) with YoY change, and six line charts by month, CY vs PY. Opened with the **Monthly** button.

![Monthly](screenshots/02_monthly.png)

### 3. Cohort Analysis
Cohort matrix: rows are start months, columns are months since start (2m … 12m). Bookmark buttons switch the matrix between **Survival, ARPU, S2A and Revenue**; the colour scale shows the strongest and weakest cohorts.

![Cohort Analysis](screenshots/03_cohort_analysis.png)

---

## 🔗 Relationships

| From | Cardinality | To |
|---|---|---|
| `daily_sales[date_key]` | * → 1 | `Calendar[Date]` |
| `daily_sales[RegionKey]` | * → 1 | `DimRegion[RegionKey]` |
| `Sales&Survival[time_key]` | * → 1 | `Calendar[Date]` |
| `Sales&Survival[RegionKey]` | * → 1 | `DimRegion[RegionKey]` |

Star schema with two fact tables (daily sales and monthly cohorts) sharing `Calendar` and `DimRegion`. `RegionKey` is city + state code, because the same city name can exist in different states:
```dax
MarketCode = SWITCH(daily_sales[name_region], "Arizona", "AZ", "Georgia", "GA", ... , daily_sales[name_region])
RegionKey  = CONCATENATE(daily_sales[area], daily_sales[MarketCode])
```

---

## 📐 DAX Measures

### Calendar table
```dax
Calendar =
ADDCOLUMNS(
    CALENDAR(DATE(YEAR(MIN(daily_sales[date_key])), 1, 1), DATE(YEAR(MAX(daily_sales[date_key])), 12, 31)),
    "Year", YEAR([Date]),
    "Month", FORMAT([Date], "mmmm"),
    "Period", FORMAT([Date], "mmmyy"),
    "DayNum", FORMAT([Date], "D"),
    "WeekNum", WEEKNUM([Date], 21),
    "DayMonth", FORMAT([Date], "MMM DD"),
    "DateOrder", VALUE(FORMAT([Date], "YYYYMM"))
)

DateWithData = 'Calendar'[Date] <= MAX(daily_sales[date_key])
```

### Base metrics
```dax
GS_1d = SUM(daily_sales[gs])                      -- gross sales (new subscriptions)
Revenue_1d = SUM(daily_sales[revenue_1d])
S2A_1d, % = DIVIDE(SUM(daily_sales[s2a_1d]), SUM(daily_sales[gs]))
ARPU_1d = DIVIDE(SUM(daily_sales[revenue_1d]), SUM(daily_sales[s2a_1d]))
```
Monthly measures (`GS`, `Revenue_1m`, `S2A_1m, %`, `ARPU_1m`) follow the same logic on `Sales&Survival`.

### Previous year and YoY
PY values are shown only for dates that already have current-year data, so the PY line does not run ahead of the CY line:
```dax
ShowValueForDates =
VAR LastDateWithData = CALCULATE(MAX(daily_sales[date_key]), REMOVEFILTERS())
RETURN MIN('Calendar'[Date]) <= LastDateWithData

GS_1d PY =
IF([ShowValueForDates],
    CALCULATE([GS_1d],
        CALCULATETABLE(DATEADD('Calendar'[Date], -1, YEAR), 'Calendar'[DateWithData] = TRUE)))

GS_1d YOY =
VAR Cur = [GS_1d]
VAR Prev = [GS_1d PY]
RETURN IF(NOT ISBLANK(Cur) && NOT ISBLANK(Prev), Cur - Prev)

GS_1d YOY % = DIVIDE([GS_1d YOY], [GS_1d PY], 0)
```
The same pattern is used for Revenue, ARPU, S2A, Survival, LTV and Paid Subs. For ratios (S2A, Survival) the KPI card shows the change in **percentage points**:
```dax
KPI Monthly Survival 3m YoY = [Survival_3m, % YOY] * 100
KPI Monthly Survival 3m YoY Colour =
IF([KPI Monthly Survival 3m YoY] < 0, "#F0626E", IF([KPI Monthly Survival 3m YoY] > 0, "#3DBE8B", "#F2C811"))
```

### Retention and LTV
```dax
Survival_3m, % = DIVIDE(SUM('Sales&Survival'[s2a_3m]), SUM('Sales&Survival'[s2a_1m]))

-- cohort matrix: average of monthly cohort rates, so large cohorts do not hide small ones
Survival_6m,% =
AVERAGEX(
    SUMMARIZE('Sales&Survival', 'Calendar'[Period], "SurvivalRate", DIVIDE([S2A_6m], [S2A_1m], 0)),
    [SurvivalRate])

ARPU_6m =
AVERAGEX(
    SUMMARIZE('Sales&Survival', 'Calendar'[Period], "ARPU", DIVIDE([Revenue_6m], [S2A_6m], 0)),
    [ARPU])

-- revenue of the first 3 months per subscriber sold; blank until all 3 months are available
LTV_3m =
IF(SUM('Sales&Survival'[revenue_1m]) <> 0 && SUM('Sales&Survival'[revenue_2m]) <> 0 && SUM('Sales&Survival'[revenue_3m]) <> 0,
    SUMX('Sales&Survival', 'Sales&Survival'[revenue_1m] + 'Sales&Survival'[revenue_2m] + 'Sales&Survival'[revenue_3m]) / [GS])
```

### Labels
```dax
Compare Label =
VAR cy = MAX('Calendar'[Year])
RETURN UNICHAR(9432) & "  CY = Current Year " & cy & "   vs   PY = Previous Year " & (cy - 1)

Cohort Label = "Cohorts " & MAX('Calendar'[Year]) & "  |  monthly retention by start month"
MaxDate = "Date as of: " & FORMAT(MAX(daily_sales[date_key]), "dd.mm.yy")
```

---

## 🔄 Power Query

| Query | Source | Transformations |
|---|---|---|
| `daily_sales` | `Daily Sales.xlsx` | All sheets of the workbook (one per state) combined with `Table.Combine`, types, sort by date |
| `Sales&Survival` | `Sales_Survival.xlsx` | Monthly cohorts: gross sales `gs`, active subscribers `s2a_1m … s2a_12m`, revenue `revenue_1m … revenue_12m`, `payability`; types |
| `DimRegion` | `DimRegion.xlsx` | City, market code, KPI region; promote headers, types |
| `Daily`, `Monthly` | — | Empty tables that hold the measures |

```m
let
    Source = Excel.Workbook(File.Contents("...\Daily Sales.xlsx"), null, true),
    Sheets = Table.SelectRows(Source, each [Kind] = "Sheet"),
    Promoted = Table.TransformColumns(Sheets, {{"Data", each Table.PromoteHeaders(_, [PromoteAllScalars=true])}}),
    Combined = Table.Combine(Promoted[Data]),
    #"Changed Type" = Table.TransformColumnTypes(Combined, {{"date_key", type date}, {"name_region", type text}, {"area", type text},
        {"gs", Int64.Type}, {"s2a_1d", Int64.Type}, {"revenue_1d", Int64.Type}}),
    #"Sorted Rows" = Table.Sort(#"Changed Type", {{"date_key", Order.Ascending}})
in
    #"Sorted Rows"
```
A new state is added as a new sheet in the workbook; the query does not change.

---

## 💡 Key Findings (FY 2026 vs FY 2025)

- **Sales are flat, revenue grows.** 2.36M subscriptions were sold (−0.1% YoY), while revenue grew **+11.2%** to 5.29bn. The growth comes from **ARPU (+11.3%, 2,331)**, not from volume.
- **Activation stays high:** 96% of sold subscriptions become active (+0.1 pp YoY).
- **Retention is the main problem.** 3-month survival fell to **55% (−12.2 pp YoY)**. Survival of the Jan–Jul 2026 cohorts drops from 71% to 61%, and the Aug–Oct cohorts only partly recover.
- **Cohorts lose about half of their subscribers in a year:** 79–84% remain after 2 months, 61–71% after 3 months, and the January cohort is at **45.9% after 12 months**. Spring and summer cohorts (Apr–Jul) lose subscribers faster than the winter ones.
- **LTV 3m still grew (+4.3%, 4,496)** because higher ARPU offsets the lower survival. Once price effects stop, this buffer runs out.
- **December 2026 (daily view):** 182.7K sales (+6.9% YoY), revenue 242.7M (+9.4%), S2A 83% (+0.4 pp); daily sales are above last year on almost every day of the month.
- **Takeaway:** the business grows through price, not through more or longer-lived subscribers. The next step is a retention programme for the first 3 months of a subscription.

---

## 🛠️ Tech Stack

| Tool | Usage |
|---|---|
| Power BI Desktop | Report, data model, bookmarks for the cohort metric switch |
| Power Query (M) | Combining all sheets of a workbook, type casting |
| DAX | Calendar, YoY / PY logic, cohort survival, ARPU and LTV, colour measures |
| Excel | Source data: daily sales, monthly cohorts, region reference |
