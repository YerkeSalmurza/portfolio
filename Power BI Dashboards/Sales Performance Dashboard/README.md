# 📈 Sales Performance Dashboard

📊 **[Live Dashboard →](https://app.powerbi.com/view?r=eyJrIjoiZWFiOWI1ZmYtNDBkMC00OGQyLWIzYWEtZmQ4NmJhOWQxOTJhIiwidCI6IjFjYTAzN2MwLTdjOGUtNDM5MS05YThiLTM0ZDMxMzdmN2EwNyJ9)**

🔒 Synthetic dataset based on real business logic. DAX measures and data model available on GitHub.

**Stack:** `Power BI` `DAX` `Power Query` `Excel`

---

## 📌 About the Dashboard

A plan-vs-actual dashboard for the sales network of a retail bank (FY 2026). It covers four products, each with its own plan and sales table:

| Code | Product |
|---|---|
| KK | Credit Card |
| ZK | Secured Loan |
| KN | Cash Loan |
| Dep | Deposits |

For each product it shows actual sales, plan execution, the gap to plan and a year-end forecast based on the run rate per working day. Filters: Period (month) and Region.

---

## 🎯 Goal

Put four separate product plans on one screen and answer:

1. How far is each product from its plan (volume and %)?
2. Where will each product finish the year at the current run rate?
3. Which months and regions pulled a product up or down?

---

## 💼 Business Objective

Help sales management decide **where to put effort**: which product needs action (pricing, product terms, regional targets) and which plan is too easy and should be raised next year. An overall "plan done" number can hide a failing product; this dashboard shows each product separately.

---

## 📸 Pages

### 1. Target Performance
Four product cards: actual sales, a gauge with plan execution %, gap to plan, forecast % and forecast (green / red by status). Below them, four combo charts with plan vs actual and plan execution % by month. The **Table view** button opens the second page.

![Target Performance](screenshots/target_performance.png)

### 2. Table View
Plan vs actual by product in one table: actual, target, % complete, gap to plan (▲ ahead / ▼ behind), forecast % and forecast, with a total row. The **Back to dashboard** button returns to the first page.

![Table View](screenshots/table_view.png)

---

## 🔗 Relationships

![Data Model](screenshots/Data_Model.png)
![Relationships Part 1](screenshots/Relationtip_1.png)
![Relationships Part 2](screenshots/Relationtip_2.png)

Sales tables link to sales divisions (`SPF`), divisions link to regions; plan tables link to regions directly. All fact tables share `Calendar`. All relationships are active.

| From | Cardinality | To |
|---|---|---|
| `KK_Sales[SPF]`, `ZK_Sales[SPF]`, `KN_Sales[SPF]`, `Dep_Sales[SPF]` | * → 1 | `DimDivisons[SPF]` |
| `DimDivisons[REGION]` | * → 1 | `DimRegion[Region]` |
| `KK_Plan[Region]`, `ZK_Plan[Region]`, `KN_Plan[Region]`, `Dep_Plan[Region]` | * → 1 | `DimRegion[Region]` |
| `KK_Sales[CARD_OPEN_DATE]`, `ZK_Sales[LOAN_DATE]`, `KN_Sales[DOG_FROMDATE]`, `Dep_Sales[DEP_OPENED_DATE]` | * → 1 | `Calendar[Date]` |
| `KK_Plan[Date]`, `ZK_Plan[Date]`, `KN_Plan[Date]`, `Dep_Plan[Date]` | * → 1 | `Calendar[Date]` |
| `Calendar[Date]` | 1 — 1 | `holiday_calendar[Date]` |

---

## 📐 DAX Measures

### Calendar and dimension tables
```dax
Calendar =
ADDCOLUMNS(
    CALENDAR(DATE(2026, 1, 1), DATE(2026, 12, 31)),
    "Year", YEAR([Date]),
    "Month", FORMAT([Date], "mmm"),
    "MonthNumber", MONTH([Date]),
    "Period", FORMAT([Date], "mmmyy"),
    "WeekDayNum", WEEKDAY([Date], 2),
    "WeekDay", SWITCH(WEEKDAY([Date], 2), 1, "Mon", 2, "Tue", 3, "Wed", 4, "Thu", 5, "Fri", 6, "Sat", "Sun"),
    "Quarter", "q. " & FORMAT([Date], "q"),
    "WeekNum", WEEKNUM([Date], 21),
    "PeriodOrder", FORMAT([Date], "YYYYMM")
)

DimRegion = SUMMARIZE(DimDivisons, DimDivisons[REGION])
```
Calculated columns in `Calendar`:
```dax
Max Date = MAX(KK_Sales[CARD_OPEN_DATE])
DateWithData = IF([Date] <= [Max Date], TRUE, FALSE)
DayType = RELATED(holiday_calendar[Day Type])
Work Day Flag =
IF('Calendar'[DayType] = "Workday" && 'Calendar'[WeekDay] = "Sat", 0.25,
    IF('Calendar'[DayType] = "Workday", 1, 0))
```
A Saturday declared as a working day counts as 0.25 of a working day.

### Working days
```dax
Work Days Count = SUM('Calendar'[Work Day Flag])
Work Days Passed = CALCULATE([Work Days Count], 'Calendar'[DateWithData] = TRUE())
Remaining Work Days = [Work Days Count] - [Work Days Passed]
```

### Product measures (same set for KK, ZK, KN, Dep)
```dax
1. KK Plan = SUM(KK_Plan[KK_Plan])
2. KK Sales = SUM(KK_Sales[KK_SALES])
3. KK Plan Execution = [2. KK Sales] - [1. KK Plan]
4. KK Plan Execution, % = DIVIDE([2. KK Sales], [1. KK Plan], 0)

5. KK Sales Forecast, % =
IF([Work Days Passed] = 0, BLANK(),
    [2. KK Sales] / [Work Days Passed] * ([Work Days Count] / [1. KK Plan]))

6. KK Sales Forecast = IF([5. KK Sales Forecast, %] = BLANK(), BLANK(), [1. KK Plan] * [5. KK Sales Forecast, %])

KK Plan MAX = SUM(KK_Plan[KK_Plan]) * 1.25      -- gauge maximum
```

### Switch by product
The `KPI` table lists the four products with an order number. One set of measures returns the right product's value, so a single visual can show all products:
```dax
2. KPI Fact =
SWITCH(SELECTEDVALUE('KPI'[Order]),
    1, [2. KK Sales],
    2, [2. ZK Sales],
    3, [2. KN Sales],
    4, [2. Dep Sales])
```
The same pattern is used for `1. KPI PLan`, `4. KPI PLan Execution`, `5. KPI PLan Execution, %`, `6. KPI Forecast, %` and `7. KPI Forecast`.

### Table view
```dax
TV Actual = SUMX(VALUES('KPI'[Order]), [2. KPI Fact])
TV Target = SUMX(VALUES('KPI'[Order]), [1. KPI PLan])
TV Forecast = SUMX(VALUES('KPI'[Order]), [7. KPI Forecast])
TV Complete % = DIVIDE([TV Actual], [TV Target])
TV Forecast % = DIVIDE([TV Forecast], [TV Target])
TV Gap = [TV Actual] - [TV Target]

TV Status Level =
VAR f = [TV Forecast %]
RETURN IF(HASONEVALUE('KPI'[KPI]) && NOT ISBLANK(f), IF(f >= 1, 3, IF(f >= 0.9, 2, 1)))

TV Status = SWITCH([TV Status Level], 3, UNICHAR(9650) & "  on track", 2, UNICHAR(9679) & "  at risk", 1, UNICHAR(9660) & "  behind")
```
`SUMX` over `KPI[Order]` makes the total row a real sum of the four products.

### Conditional formatting and labels
```dax
KPI Plan Execution Colour FX =
VAR PlEx = [4. KPI PLan Execution]
RETURN IF(NOT ISBLANK(PlEx), IF(PlEx < 0, "#DE6A73", "#35AE78"), "#000000")

KPI Forecast Colour, % =
VAR PlEx = [6. KPI Forecast, %]
RETURN IF(NOT ISBLANK(PlEx), IF(PlEx < 0.5, "#DE6A73", IF(PlEx < 0.8, "#D4AF37", "#27AE60")), "#000000")

TV Status Colour =
VAR f = [TV Forecast %]
RETURN IF(ISBLANK(f), "#1F2430", IF(f >= 1, "#2E9E6B", IF(f >= 0.9, "#B8860B", "#D04E5C")))

MaxDate = "Data as of: " & FORMAT(MAX(KK_Sales[CARD_OPEN_DATE]), "dd-mmm-yyyy")
```

---

## 🔄 Power Query

All tables are loaded from one workbook, `Datasets 2026.xlsx` (one sheet per table). Each query: promote headers → set types → reorder columns → sort by date. Queries are grouped by product.

![Power Query](screenshots/Power_Query.png)

| Group | Queries |
|---|---|
| Dimensions | `KPI` (product list for the switch measures), `DimDivisons` (division → region), `holiday_calendar` |
| Credit Cards | `KK_Plan`, `KK_Sales` |
| Secured Loans | `ZK_Plan`, `ZK_Sales` |
| Cash Loans | `KN_Plan`, `KN_Sales` |
| Deposits | `Dep_Plan`, `Dep_Sales` |
| Other | `Measure_Table` (holds the measures) |

---

## 💡 Key Findings (FY 2026)

- **Overall the plan is 118% done**: 507,470 products sold against a target of 429,854 (**+77,616**).
- **Deposits over-delivered the most**: 216,920 vs 149,987 (144.6%). Deposits were above plan every month and reached 225% of the monthly plan in December, so this plan looks too low.
- **Credit Cards (104.8%) and Cash Loans (105.7%) are above plan**, but both weakened at the end of the year: Credit Cards were at 81–92% in Oct–Dec (and 66% in February), Cash Loans at 79–94% in Oct–Dec.
- **Secured Loans is the only product below plan**: 18,031 vs 20,707 (87.1%, **−2,676**). It missed the plan in 11 of 12 months (only January hit 122%), so this is a steady problem, not a one-off dip.
- **Takeaway:** the overall 118% comes from deposits; the secured-loan gap needs its own action.

---

## 🛠️ Tech Stack

| Tool | Usage |
|---|---|
| Power BI Desktop | Report, data model, gauges, page navigation buttons |
| Power Query (M) | Loading 11 sheets from one workbook, type casting, query groups |
| DAX | Working-day forecast, product switch measures, table view totals, conditional formatting |
| Excel | Source data: plans and sales per product, divisions, holiday calendar |
