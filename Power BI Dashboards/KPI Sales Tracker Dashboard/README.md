# 📊 KPI Sales Tracker Dashboard

📊 **[Live Dashboard →](https://app.powerbi.com/view?r=eyJrIjoiZjZhNjZhNDAtNWMzZC00N2I3LTg4NzctMTkyMzBhYzVjODZhIiwidCI6IjFjYTAzN2MwLTdjOGUtNDM5MS05YThiLTM0ZDMxMzdmN2EwNyJ9)**

🔒 Synthetic dataset based on real business logic. DAX measures and data model available on GitHub.

**Stack:** `Power BI` `DAX` `Power Query` `Excel`

---

## 📌 About the Dashboard

A sales plan tracker for a retail network in **18 regions of Kazakhstan** (FY 2026). It compares actual sales with the plan by region and by month, ranks the regions and forecasts where each region will finish the period. The forecast counts only **working days**, so public holidays and weekends do not distort the run rate.

---

## 🎯 Goal

Answer three questions on one screen:

1. **Are we on plan?** Plan vs actual and % completion by region and by month.
2. **Who leads and who lags?** Regions ranked by sales volume, with the top 3 and the bottom 2 highlighted.
3. **Where will we land?** A run-rate forecast per region and the bottom 3 regions by forecast.

Every KPI card also shows the change vs the previous month (MoM).

---

## 💼 Business Objective

Give regional sales management an early signal: which regions will miss the plan **while there is still time to act** (reallocate targets, run local campaigns, support weak branches), instead of finding out at the end of the month or year.

---

## 📸 Pages

The header on every page holds navigation buttons (Plan vs Actual · Rate · Forecast), the Month and Region slicers and a `Last data for:` badge.

### 1. Plan vs Actual
Six KPI cards (Plan, Actual, % Completion, Completion gap, Forecast %, Forecast), each with a MoM change. Plan vs actual with % completion by region (top chart) and by month (bottom chart). Tooltips are enabled; visuals respond to the slicers.

![Plan vs Actual](screenshots/01_plan-vs-actual.png)

### 2. Rate
Sales volume by region and by month. The top 3 regions are blue and the bottom 2 are red; the colour comes from a DAX measure.

![Rate](screenshots/02_rate.png)

### 3. Forecast
A banner with the bottom 3 regions by forecast, and a table by region: plan, actual, % completion, remaining volume, forecast %, forecast, working days, days passed, remaining days and rank with an emoji indicator.

![Forecast](screenshots/03_forecast.png)

---

## 🔗 Relationships

![Relationships Model View](screenshots/Relation_1.png)
![Manage Relationships](screenshots/Relation_2.png)

| From | Cardinality | To |
|---|---|---|
| `Sales[DOG_FROMDATE]` | * → 1 | `Calendar[Date]` |
| `Sales[FILIAL]` | * → 1 | `DimRegion[Region]` |
| `Plan[Date]` | * → 1 | `Calendar[Date]` |
| `Plan[Region]` | * → 1 | `DimRegion[Region]` |
| `holiday_calendar[Date]` | 1 — 1 | `Calendar[Date]` |

Star schema: two fact tables (`Sales`, `Plan`) share the `Calendar` and `DimRegion` dimensions, so one Month or Region slicer filters plan and actual at the same time.

---

## 📐 DAX Measures

### Calendar table
```dax
Calendar =
ADDCOLUMNS(
    CALENDAR(
        DATE(YEAR(MIN(MIN(Sales[DOG_FROMDATE]), MIN(Plan[Date]))), 1, 1),
        DATE(YEAR(MAX(MAX(Sales[DOG_FROMDATE]), MAX(Plan[Date]))), 12, 31)
    ),
    "Year", YEAR([Date]),
    "Month", FORMAT([Date], "mmm"),
    "MonthNumber", MONTH([Date]),
    "Period", FORMAT([Date], "mmmyy"),
    "WeekDayNum", WEEKDAY([Date], 2),
    "WeekDay", SWITCH(WEEKDAY([Date], 2), 1, "Mon", 2, "Tue", 3, "Wed", 4, "Thu", 5, "Fri", 6, "Sat", "Sun"),
    "PeriodOrder", FORMAT([Date], "YYYYMM")
)
```
Calculated columns:
```dax
DateWithData = 'Calendar'[Date] <= MAX(Sales[DOG_FROMDATE])   -- page filter: hides future dates
DayType = RELATED(holiday_calendar[Day Type])
```

![Filter](screenshots/Filter.png)

### Main KPIs
```dax
Plan = SUM(Plan[Plan])
Sales = SUM(Sales[Sales])
Plan Execution = [Sales] - [Plan]
Plan Execution, % = DIVIDE([Sales], [Plan], 0)
```

### Working days and forecast
```dax
Work Days Count = SUM(holiday_calendar[Work Day Flag])

Work Days Passed =
CALCULATE(
    [Work Days Count],
    KEEPFILTERS('Calendar'[DateWithData] = TRUE())
)

Remaining Work Days = [Work Days Count] - [Work Days Passed]

Sales Forecast, % =
IF([Work Days Passed] = 0, BLANK(),
    [Sales] / [Work Days Passed] * ([Work Days Count] / [Plan]))

Sales Forecast = IF([Sales Forecast, %] = BLANK(), BLANK(), [Plan] * [Sales Forecast, %])
```
Work days are counted up to the **last date with sales data** (not up to `TODAY()`), so the forecast stays correct when the data is loaded in advance or refreshed late.

### Month-over-month (MoM)
The current month is cut at the last date with data and compared with the **same number of days** of the previous month, so a half-finished month is not compared with a full one:
```dax
MoM Sales % =
VAR _maxData = CALCULATE(MAX(Sales[DOG_FROMDATE]), REMOVEFILTERS('Calendar'))
VAR _curEnd = MIN(MAX('Calendar'[Date]), _maxData)
VAR _curStart = DATE(YEAR(_curEnd), MONTH(_curEnd), 1)
VAR _curMonthEnd = EOMONTH(_curStart, 0)
VAR _prevStart = EDATE(_curStart, -1)
VAR _prevMonthEnd = EOMONTH(_prevStart, 0)
VAR _prevEnd = IF(_curEnd = _curMonthEnd, _prevMonthEnd, EDATE(_curEnd, -1))
VAR _cur = CALCULATE([Sales], DATESBETWEEN('Calendar'[Date], _curStart, _curEnd), REMOVEFILTERS('Calendar'))
VAR _prev = CALCULATE([Sales], DATESBETWEEN('Calendar'[Date], _prevStart, _prevEnd), REMOVEFILTERS('Calendar'))
RETURN IF(NOT ISBLANK(_prev), DIVIDE(_cur - _prev, _prev))
```
The same pattern is used for `MoM Plan %`, `MoM Plan Execution`, `MoM Plan Execution pp` and `MoM Forecast pp` (changes of ratios in percentage points).

### Ranking and labels
```dax
Sales Region Rank = RANKX(ALL(DimRegion[Region]), [Sales], , DESC, Dense)
Forecast,% Rank = RANKX(ALL(DimRegion[Region]), [Sales Forecast, %], , DESC, Dense)

Foreast% Emoji Rank =
IF(HASONEVALUE(DimRegion[Region]),
    LOOKUPVALUE(EmojiTable[Emoji], EmojiTable[Rank], [Forecast,% Rank]))

AntiTop3_KK_Forecast_Text =
VAR CurrentPeriod = SELECTEDVALUE(Calendar[Period], "for the entire period")
VAR MaxRank = MAXX(ALL(DimRegion), [Sales FC Rank])
VAR Bottom3 =
    TOPN(3,
        FILTER(ALL(DimRegion), NOT(ISBLANK([Sales Forecast, %])) && [Sales FC Rank] >= MaxRank - 2),
        [Sales FC Rank], ASC)
RETURN
    "🔻 Bottom 3 Regions by Forecast for " & CurrentPeriod & ":" & UNICHAR(10) &
    CONCATENATEX(Bottom3, "• " & DimRegion[Region] & ": " & FORMAT([Sales Forecast, %], "0.00 %", "en-US"), UNICHAR(10))

Selected Region = IF(HASONEVALUE(DimRegion[Region]), "Selected: " & VALUES(DimRegion[Region]), "All regions selected")
Selected Month = IF(HASONEVALUE('Calendar'[Period]), "Selected: " & VALUES('Calendar'[Period]), "All months selected")
MaxDate = "Last data for: " & FORMAT(MAX(Sales[DOG_FROMDATE]), "dd mmm")
```
`EmojiTable` is a `DATATABLE` that maps rank 1–3 to 😊, 4–15 to 😐 and 16–18 to 😨.

### Conditional formatting
```dax
Sales Region Colour HEX =
VAR CurrentRank = [Sales Region Rank]
VAR MaxRank = CALCULATE(MAXX(ALLSELECTED(DimRegion), [Sales Region Rank]), ALLSELECTED('Calendar'))
RETURN IF(CurrentRank <= 3, "#335F80",
       IF(CurrentRank = MaxRank || CurrentRank = MaxRank - 1, "#EB082E", "#E6E6E6"))

Plan Execution Colour HEX = IF(NOT ISBLANK([Plan Execution]), IF([Plan Execution] < 0, "#DE6A73", "#35AE78"), "#000000")

MoM Sales Colour HEX = IF([MoM Sales %] < 0, "#DE6A73", IF([MoM Sales %] > 0, "#35AE78", "#D4AF37"))
```

---

## 🔄 Power Query

All sources are Excel files in one folder. The folder path and the last reporting date are **parameters** (`DataFolder`, `LastDate`), so the report can be moved to another folder or cut at a given date without editing queries.

![Power Query](screenshots/PowerQuery.png)

| Query | Source | Transformations |
|---|---|---|
| `Sales` | `Sales_2026.xlsx` | Promote headers, types, filter `DOG_FROMDATE <= LastDate` |
| `Plan` | `Plan_2026.xlsx` | Promote headers, **Unpivot Other Columns** (month columns → `Date`, `Plan` rows), types |
| `DimRegion` | `DimRegion.xlsx` | Promote headers, rename `FILIAL` → `Region` |
| `holiday_calendar` | `holiday_calendar.xlsx` | Day type (Workday / Weekend / Holiday) and `Work Day Flag` for 2026 |
| `Meauseres` | — | Empty table that holds the measures |

The plan comes as a wide table (one column per month), so it is unpivoted into rows:

![Transform](screenshots/Transform.png)

```m
#"Unpivoted Other Columns" = Table.UnpivotOtherColumns(#"Promoted Headers", {"Region"}, "Date", "Plan"),
#"Changed Type" = Table.TransformColumns(#"Unpivoted Other Columns", {
    {"Region", Text.From, type text},
    {"Date", each Date.FromText(_, [Format="yyyy-MM-dd"]), type date},
    {"Plan", Int64.From, Int64.Type}})
```

---

## 💡 Key Findings (FY 2026, data as of 31 Dec)

- **The plan was 95.5% complete**: 155,976 sales against a plan of 163,414, a gap of **−7,438**.
- **Only 6 of 18 regions hit the plan**: Pavlodar (111.6%), Petropavl (105.7%), Karaganda (105.3%), Taldykorgan (102.8%), Zhezkazgan (102.3%) and Kostanay (100.9%).
- **The biggest regions drive the gap.** Almaty (94.7%, −1,735), Astana (92.0%, −1,657) and Shymkent (88.6%, −1,556) together miss 4,948 sales, two thirds of the total gap.
- **Bottom 3 by completion:** Aktau (86.3%), Kokshetau (87.1%) and Kyzylorda (87.3%).
- **January is the weakest month by volume** (8,241 sales) and **April has the lowest completion** (91%); March came closest to plan (99%). From July on, completion stayed at 92–97%, so there was no catch-up at year end.
- **Sales are concentrated:** Almaty and Astana make up 32% of all sales.

---

## 🛠️ Tech Stack

| Tool | Usage |
|---|---|
| Power BI Desktop | Report, data model, navigation buttons, tooltips |
| Power Query (M) | Parameters, unpivot of the plan, type casting |
| DAX | Calendar, working-day forecast, MoM, ranking, conditional formatting |
| Excel | Source data: sales, plan, regions, holiday calendar |
