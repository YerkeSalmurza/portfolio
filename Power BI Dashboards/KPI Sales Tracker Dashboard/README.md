# 📊 KPI Sales Tracker Dashboard

📊 **[Live Dashboard →](https://app.powerbi.com/view?r=eyJrIjoiZjZhNjZhNDAtNWMzZC00N2I3LTg4NzctMTkyMzBhYzVjODZhIiwidCI6IjFjYTAzN2MwLTdjOGUtNDM5MS05YThiLTM0ZDMxMzdmN2EwNyJ9)**

🔒 Synthetic dataset based on real business logic. DAX measures and data model available on GitHub.

**Stack:** `Power BI` `DAX` `Power Query` `Excel`

---

## 🎯 Goal

Give regional sales management one place to answer three questions every day:

1. **Are we on plan?** Plan vs actual for 18 regions of Kazakhstan, by month and for the year.
2. **Who leads and who lags?** Regions ranked by volume, with the leaders and outsiders highlighted.
3. **Where will we land?** A run-rate forecast that counts only **working days** (public holidays and weekends excluded), so the manager sees which regions will miss the plan while there is still time to act.

Each KPI card also shows the change vs the previous month (MoM), so the trend is visible without opening another page.

---

## 💡 Key Findings (FY 2026, data as of 31 Dec)

- **The plan was 95.5% complete**: 155,976 sales against a plan of 163,414, a gap of **−7,438**.
- **Only 6 of 18 regions hit the plan**: Pavlodar (111.6%), Petropavl (105.7%), Karaganda (105.3%), Taldykorgan (102.8%), Zhezkazgan (102.3%) and Kostanay (100.9%).
- **The biggest regions drive the gap.** Almaty (94.7%, −1,735), Astana (92.0%, −1,657) and Shymkent (88.6%, −1,556) together miss 4,948 sales, two thirds of the total gap. Fixing the top 3 matters more than pushing small regions.
- **Bottom 3 by completion:** Aktau (86.3%), Kokshetau (87.1%) and Kyzylorda (87.3%).
- **January is the weakest month by volume** (8,241 sales), and **April has the lowest completion** (91%). March came closest to plan (99%). From July on, monthly completion stayed at 92–97%, so there was no catch-up at year end.
- **Sales are concentrated:** Almaty and Astana make up 32% of all sales.

---

## 📸 Dashboard Pages

The header holds navigation buttons (Plan vs Actual · Rate · Forecast), the Month and Region slicers and a `Last data for:` badge.

### 1. Plan vs Actual
Six KPI cards on the left (Plan, Actual, % Completion, Completion gap, Forecast %, Forecast), each with a MoM change. On the right: plan vs actual with % completion by region (top) and by month (bottom). Tooltips are enabled and visuals respond to the slicers.

![Plan vs Actual](screenshots/01_plan-vs-actual.png)

### 2. Rate
Sales volume by region and by month. The top 3 regions are highlighted in blue and the bottom 2 in red; the colour is calculated with DAX (`Sales Region Colour HEX`).

![Rate](screenshots/02_rate.png)

### 3. Forecast
A banner lists the bottom 3 regions by forecast. Below it, a table by region shows plan, actual, % completion, remaining volume, forecast %, forecast, working days, days passed, remaining days and the rank with an emoji indicator.

![Forecast](screenshots/03_forecast.png)

---

## ⚙️ ETL: Data Load and Transformation in Power Query

All data sources are in Excel format — this is a sample dataset.

![Power Query](screenshots/PowerQuery.png)

**Dimension tables:**
- `holiday_calendar` — used for forecast calculations. It helps to exclude public holidays and weekends from the working days
- `DimRegion` — used to link plan and actual data, and also used in filters

**Fact tables:**
- `Plan` — contains planned values for 2026 by region and date
- `Sales` — contains actual sales data for 2026

There were only a few transformations applied in Power Query. Only the **Plan** table was transformed using the **Unpivot Other Columns** function to convert monthly columns into rows with a unified "Date" and "Plan" structure.

![Transform](screenshots/Transform.png)

Additionally, column data types were set to the appropriate formats —
**Date** columns were converted to date format, and **Plan** values were set to numeric format.

---

## 🔗 Relationships

![Relationships Model View](screenshots/Relation_1.png)
![Manage Relationships](screenshots/Relation_2.png)

| From | Relationship | To |
|------|-------------|-----|
| holiday_calendar (Date) | 1 — 1 | Calendar (Date) |
| Plan (Date) | * — 1 | Calendar (Date) |
| Plan (Region) | * — 1 | DimRegion (Region) |
| Sales (DOG_FROMDATE) | * — 1 | Calendar (Date) |
| Sales (FILIAL) | * — 1 | DimRegion (Region) |

These relationships ensure proper filtering and aggregation across fact tables and dimensions.
Each connection helps maintain data integrity and enables correct visuals in the report.
This structure also allows users to use regional and time-based filters effectively.

---

## 📐 DAX Measures

### Calendar Table

A Calendar table was created, which takes the **minimum** and **maximum** dates from the Sales table:
```dax
Calendar = ADDCOLUMNS(
    CALENDAR(
        DATE(YEAR(MIN(MIN(Sales[DOG_FROMDATE]), MIN(Plan[Date]))), 1, 1),
        DATE(YEAR(MAX(MAX(Sales[DOG_FROMDATE]), MAX(Plan[Date]))), 12, 31)
    ),
    "Year", YEAR([Date]),
    "Month", FORMAT([Date], "mmm", "ru-ru"),
    "MonthNumber", MONTH([Date]),
    "Period", FORMAT([Date], "mmmyy", "ru-ru"),
    "WeekDayNum", WEEKDAY([Date], 2),
    "WeekDay",
        IF(WEEKDAY([Date], 2) = 1, "Mon",
        IF(WEEKDAY([Date], 2) = 2, "Tue",
        IF(WEEKDAY([Date], 2) = 3, "Wed",
        IF(WEEKDAY([Date], 2) = 4, "Thu",
        IF(WEEKDAY([Date], 2) = 5, "Fri",
        IF(WEEKDAY([Date], 2) = 6, "Sat", "Sun")))))),
    "Quarter", "кв. " & FORMAT([Date], "q"),
    "PeriodOrder", FORMAT([Date], "YYYYMM")
)
```

**DateWithData** — a calculated column that returns `TRUE` if the date ≤ max available date.
Used as a **page-level filter** to exclude future dates from the visuals:
```dax
DateWithData =
'Calendar'[Date] <= MAX(Sales[DOG_FROMDATE])
```

![Filter](screenshots/Filter.png)

**DayType** — brings the day type (e.g., Workday, Weekend, Holiday) from the holiday calendar:
```dax
DayType = RELATED(holiday_calendar[Day Type])
```

**Virtual Table for Ranking** — an additional table with emoji icons used to color ranks by region:
```dax
EmojiTable =
DATATABLE (
    "Rank", INTEGER, "Emoji", STRING,
    {
        { 1, "😊" }, { 2, "😊" }, { 3, "😊" },
        { 4, "😐" }, { 5, "😐" }, { 6, "😐" },
        { 7, "😐" }, { 8, "😐" }, { 9, "😐" },
        { 10, "😐" }, { 11, "😐" }, { 12, "😐" },
        { 13, "😐" }, { 14, "😐" }, { 15, "😐" },
        { 16, "😨" }, { 17, "😨" }, { 18, "😨" }
    }
)
```

---

### 1. Main KPI Measures
```dax
Plan =
SUM(Plan[Plan])
```
```dax
Sales =
SUM(Sales[Sales])
```
```dax
Plan Execution =
Meauseres[Sales] - Meauseres[Plan]
```
```dax
Plan Execution, % =
DIVIDE(Meauseres[Sales], Meauseres[Plan], 0)
```
```dax
Sales Forecast =
IF([Sales Forecast, %] = BLANK(), BLANK(), [Plan] * [Sales Forecast, %])
```
```dax
Sales Forecast, % =
IF(
    [Work Days Passed] = 0,
    BLANK(),
    [Sales] / [Work Days Passed] * ([Work Days Count] / [Plan])
)
```

---

### 2. Calendar-Based Measures
```dax
MaxDate =
"Last data for: " & FORMAT(MAX(Sales[DOG_FROMDATE]), "dd mmm")
```
```dax
Remaining Work Days =
[Work Days Count] - [Work Days Passed]
```
```dax
Work Days Count =
SUM(holiday_calendar[Work Day Flag])
```
```dax
Work Days Passed =
CALCULATE(
    [Work Days Count],
    KEEPFILTERS('Calendar'[DateWithData] = TRUE())
)
```
Work days are counted up to the **last date with sales data** (not up to `TODAY()`), so the forecast stays correct when the dataset is loaded in advance or refreshed with a delay.

---

### 3. Month-over-Month (MoM) Measures

The KPI cards compare the selected month with the previous one. For sales, the current month is cut at the last date with data and compared with the **same number of days** of the previous month, so a half-finished month is not compared with a full one:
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
The same pattern is used for `MoM Plan %`, `MoM Plan Execution`, `MoM Plan Execution pp` (change of completion in percentage points) and `MoM Forecast pp`. Each has a colour measure (red / green / amber) for conditional formatting:
```dax
MoM Sales Colour HEX =
IF([MoM Sales %] < 0, "#DE6A73", IF([MoM Sales %] > 0, "#35AE78", "#D4AF37"))
```

---

### 4. UX/UI Measures
```dax
AntiTop3_KK_Forecast_Text =
VAR CurrentPeriod = SELECTEDVALUE(Calendar[Period], "for the entire period")
VAR MaxRank = MAXX(ALL(DimRegion), [Sales FC Rank])
VAR Bottom3 =
    TOPN(3,
        FILTER(ALL(DimRegion),
            NOT(ISBLANK([Sales Forecast, %])) && [Sales FC Rank] >= MaxRank - 2),
        [Sales FC Rank], ASC)
VAR Result =
    CONCATENATEX(Bottom3,
        "• " & DimRegion[REGION] & ": " & FORMAT([Sales Forecast, %], "0.00 %", "en-US"),
        UNICHAR(10))
RETURN
    "🔻 Bottom 3 Regions by Forecast for " & CurrentPeriod & ":" & UNICHAR(10) & Result
```
```dax
Foreast% Emoji Rank =
IF(HASONEVALUE(DimRegion[REGION]),
    LOOKUPVALUE(EmojiTable[Emoji], EmojiTable[Rank], [Forecast,% Rank]))
```
```dax
Forecast,% Rank =
RANKX(ALL(DimRegion[Region]), [Sales Forecast, %], , DESC, Dense)
```
```dax
Plan Execution Colour, % HEX =
VAR PlEx = [Plan Execution, %]
RETURN
IF(NOT(ISBLANK(PlEx)),
    IF(PlEx < 0.5, "#DE6A73",
    IF(PlEx <= 0.8, "#D4AF37",
    "#27AE60")))
```
```dax
Sales Region Colour HEX =
VAR CurrentRank = [Sales Region Rank]
VAR MaxRank = CALCULATE(MAXX(ALLSELECTED(DimRegion), [Sales Region Rank]), ALLSELECTED('Calendar'))
RETURN
IF(CurrentRank <= 3, "#335F80",
IF(CurrentRank = MaxRank || CurrentRank = MaxRank - 1, "#EB082E", "#E6E6E6"))
```
```dax
Sales Region Rank =
RANKX(ALL(DimRegion[Region]), [Sales], , DESC, Dense)
```
```dax
Selected Month =
IF(HASONEVALUE('Calendar'[Period]),
    "Selected: " & VALUES('Calendar'[Period]),
    "All months selected")
```
```dax
Selected Region =
IF(HASONEVALUE(DimRegion[Region]),
    "Selected: " & VALUES(DimRegion[Region]),
    "All regions selected")
```

---

## 🔒 Row-Level Security (RLS)

- **Supervisor of Almaty** can see KPI metrics only for *Almaty city*
- **Akmola Regional Manager** has access to data for both *Astana* and *Kokshetau*

![RLS Setup](screenshots/RLS_Set.png)
![RLS View](screenshots/RLS_View.png)
