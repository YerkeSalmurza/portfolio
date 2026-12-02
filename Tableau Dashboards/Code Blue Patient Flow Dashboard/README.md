# 🚑 Code Blue — Emergency Operations & Patient Flow Analytics

A Tableau dashboard on the emergency departments of 11 NHS and private hospitals in the UK: patient flow, bottlenecks from arrival to treatment, bed occupancy, staff burnout and financial results.

📊 **[Live Dashboard (Tableau Public) →](https://public.tableau.com/app/profile/yerke.salmurza/viz/CodeBlueEmergencyOperationsPatientFlowAnalytics/PatientFlowOverview)**

**Stack:** `Tableau` `LOD Expressions` `Table Calculations` `Excel`

---

## 🏆 About the challenge

This project is based on the brief for **[FP20 Analytics Challenge 38](https://fp20analytics.com/live-challenge/)**, *Code Blue — Emergency Operations & Patient Flow Analytics*. FP20 Analytics runs open data visualization challenges: participants get a dataset and a business brief and build a report that answers it. Challenge 38 ran from 25 May to 29 June 2026, in collaboration with ZoomCharts.

I took the brief and dataset as a portfolio project and built the solution in Tableau.

**The brief:** use analytics to understand operational performance, find pressure points and support better decisions. The analysis should show how emergency care performance affects patient outcomes, operational efficiency and resource coordination, and connect arrival patterns, triage demand, waiting times, treatment flow, bed capacity, staff workload and discharge to real outcomes: fewer bottlenecks, faster care pathways, better patient experience and operational readiness.

**Dataset:** an Excel workbook with 11 sheets and ~32.6K rows (hospitals, departments, doctors, diagnoses, patients, regions, dates, patient visits, staff shifts, monthly financials) plus a data dictionary. Synthetic data provided by the organizers.

**Requirements:**
- All tools allowed (the ZoomCharts prize track required Power BI with ZoomCharts visuals)
- Maximum 3 report pages
- 16:9 canvas

**Judging criteria:**
| Criterion | Max points |
|---|---|
| How easy is it to understand the data? | 10 |
| How easy is the report to use? | 14 |
| How good is the design and is it suitable for its purpose? | 10 |

### Key questions from the brief and where they are answered

| # | Question | Where |
|---|---|---|
| 1 | How do beds change over time, and what trend patterns should leaders watch? | Overview: *Monthly visits and bed occupancy*; Workforce: *Average and peak bed occupancy* |
| 2 | Which hospitals account for the highest activity, pressure or performance variation? | Overview: *Quality measures by hospital*; Bottlenecks: *Door to treatment vs network average* |
| 3 | Which measures show the strongest improvement or decline? | MoM arrows on every KPI card; Workforce: *Treatment delay: 2024 vs 2025* |
| 4 | Where are the biggest gaps, risks or inefficiencies in the process? | Bottlenecks: door → triage → treatment KPIs, *Treatment delay by severity level* |
| 5 | Which groups or dimensions explain the biggest differences in performance? | Overview: *30-day readmission by hospital type*; Bottlenecks: *by payer*, *by season* |
| 6 | How do key metrics compare across important business segments? | Filters by year, region, hospital type and hospital; cross-filtering on every chart |
| 7 | Are there outliers or unusual patterns that need investigation? | Sandwell General across all three pages; *Arrivals by hour and day of week* heatmap |
| 8 | Which factors are most connected to better or worse outcomes? | Workforce: *Staff burnout vs readmission rate*; Bottlenecks: *Satisfaction by treatment delay* |
| 9 | Where are the strongest opportunities for operational improvement? | **Key insights** panel on each page |
| 10 | What practical recommendations should leaders prioritise? | **Recommendations** in the Key insights panel (see below) |

---

## 📋 Layout

**Dashboards (3):**
1. **Patient Flow Overview:** visits, waiting time, length of stay and quality of care
2. **Patient Flow & Bottlenecks:** where time is lost from arrival → triage → treatment
3. **Workforce, Capacity & Readiness:** beds, staffing, year-on-year change and finances

**On every page:**
- Global filters: **Year**, **Region**, **Hospital Type**, **Hospital**
- KPI cards: value + last month vs previous month (▲/▼) + monthly sparkline
- **💡 Key insights** button: a pop-up panel (show/hide container) with findings and recommendations
- Every chart works as a filter (15 dashboard filter actions)
- Each chart has a subtitle explaining how to read it ("bars = visits · line = avg occupancy · click a month to filter")

---

## 🗂️ Data source

Excel file `Code Blue — Emergency Operations & Patient Flow Analytics_C38.xlsx` (11 sheets, ~32.6K rows) → Tableau Extract (.hyper).

**Fact tables:**
- `Fact_Patient_Visits`: visits with arrival, triage and treatment start times, waiting time, treatment delay, length of stay, outcomes, satisfaction, complaints
- `Fact_Staffing`: shifts with overtime, absences, burnout index
- `Fact_Financials`: monthly by hospital: revenue, operating cost, bed occupancy, margin

**Dimensions:** `Dim_Date`, `Dim_Hospital`, `Dim_Department`, `Dim_Doctor`, `Dim_Diagnosis`, `Dim_Patient`, `Dim_Region`

---

## 🔗 Data model (Relationships)

A logical model built on relationships (not joins), so each fact table is aggregated at its own level of detail.

| Fact | Dimension | Condition |
|---|---|---|
| Fact_Patient_Visits | Dim_Date | `DATE([Arrival_DateTime]) = [Full_Date]` |
| Fact_Staffing | Dim_Date | `[Shift_Date] = [Full_Date]` |
| Fact_Financials | Dim_Date | `INT([Year]) * 10000 + INT([Month]) * 100 + 1 = [Date_Key]` |
| Fact_Patient_Visits, Fact_Staffing, Fact_Financials | Dim_Hospital | `[Hospital_Name]` |
| Fact_Patient_Visits, Fact_Staffing | Dim_Department | `[Department_ID]` |
| Fact_Patient_Visits | Dim_Doctor / Dim_Diagnosis / Dim_Patient | `[Doctor_ID]` / `[Diagnosis_Category] = [Diagnosis_ID]` / `[Patient_ID]` |

> `Fact_Financials` is stored at year + month level, so the date key is built with an expression directly in the relationship.

---

## 📐 Calculated fields

### "Last month vs previous month" logic (used by every KPI card)

The last month is found within the selected year with a FIXED LOD, so the cards work for any value of the Year filter.

```sql
// Last Month
{FIXED YEAR([Arrival_DateTime]) : MAX(DATETRUNC('month', [Arrival_DateTime]))}
```
```sql
// Prev Month
DATEADD('month', -1, [Last Month])
```

Same anchors for shifts and financials:
```sql
// v2 Staff Last Month
{FIXED YEAR([Shift_Date]) : MAX(DATETRUNC('month', [Shift_Date]))}
```
```sql
// v2 Fin Month
MAKEDATE([Year (Fact!Financials)], [Month (Fact!Financials)], 1)

// v2 Fin Last Month
{FIXED [Year (Fact!Financials)] : MAX([v2 Fin Month])}
```

▲/▼ arrows are separate fields so each can have its own color:
```sql
// Visits MoM Arrow Up
IF [Visits MoM %] > 0 THEN "▲" END

// Visits MoM Arrow Down
IF [Visits MoM %] < 0 THEN "▼" END
```

---

### Dashboard 1 — Patient Flow Overview

**Goal:** overall load and quality of care, seasonality, problem hospitals.

![Patient Flow Overview](screenshots/01_patient_flow_overview.png)

**KPI cards:** Patient visits · Avg wait · Avg length of stay · Satisfaction · Mortality rate · 30-day readmission

```sql
// Visits Count
COUNTD([Visit_ID])

// Visits Last Month
COUNTD(IF DATETRUNC('month', [Arrival_DateTime]) = [Last Month] THEN [Visit_ID] END)

// Visits Prev Month
COUNTD(IF DATETRUNC('month', [Arrival_DateTime]) = DATEADD('month', -1, [Last Month]) THEN [Visit_ID] END)

// Visits MoM %
[Visits Last Month] / [Visits Prev Month] - 1
```
```sql
// Avg Wait Minutes
AVG([Wait_Time_Minutes])

// Median Wait Field — caption under the KPI: the median shows that long waits pull the average up
MEDIAN([Wait_Time_Minutes])

// Wait Last Month
AVG(IF DATETRUNC('month', [Arrival_DateTime]) = [Last Month] THEN [Wait_Time_Minutes] END)

// Wait MoM %
[Wait Last Month] / [Wait Prev Month] - 1
```
```sql
// Avg LOS Hours
AVG([Length_of_Stay_Hours])
```
```sql
// Satisfaction Score Avg
AVG([Satisfaction_Score])

// Satisfaction MoM — difference in points, not %
[Satisfaction Last Month] - [Satisfaction Prev Month]
```
```sql
// Mortality Rate
AVG(INT([Mortality_Flag]))

// Deaths
SUM(INT([Mortality_Flag]))

// Mortality MoM pp — change in percentage points
([Mortality Last Month] - [Mortality Prev Month]) * 100
```
```sql
// Readmission Rate
AVG(INT([Readmission_30_Days_Flag]))

// Readmission vs Target — highlight against the NHS 11% target
IF [Readmission Rate] >= 0.11 THEN "Above target" ELSE "On target" END

// Readmission MoM pp
([Readmission Last Month] - [Readmission Prev Month]) * 100
```

**Charts:**
- **Monthly visits and bed occupancy:** bars (visits) + line (average bed occupancy), dashed line = 85% target
- **Arrivals by hour and day of week:** heatmap
  ```sql
  // Arrival Hour
  DATEPART('hour', [Arrival_DateTime])
  ```
- **30-day readmission by hospital type:** types above the NHS target are highlighted in orange (`Readmission vs Target`)
- **Time to treatment by department:** stacked bar of waiting time + treatment delay
  ```sql
  // Avg Treatment Delay
  AVG([Treatment_Delay_Minutes])

  // Avg Time to Treatment
  [Avg Wait Minutes] + [Avg Treatment Delay]
  ```
- **Quality measures by hospital:** highlight table across 5 measures, sorted by readmission. The column headers are `MIN(1)` helper fields (`Readmission, %`, `Satisfaction`, `Mortality, %`, `Bed occupancy, %`, `Burnout index`); the values are shown as mark labels.
  ```sql
  // Bed Occupancy Rate Avg
  AVG([Bed_Occupancy_Rate])

  // Burnout Index Avg
  AVG([Burnout_Risk_Index])
  ```

---

### Dashboard 2 — Patient Flow & Bottlenecks

**Goal:** find the stage (arrival → triage → treatment) where time is lost, and how waiting affects patient experience.

![Patient Flow & Bottlenecks](screenshots/02_patient_flow_bottlenecks.png)

**KPI cards:** Door to triage · Door to treatment · Waits over 4 hours · Complaint rate

```sql
// v2 Door to Triage (min)
AVG(DATEDIFF('minute', [Arrival_DateTime], [Triage_DateTime]))

// v2 Door to Triage Median
MEDIAN(DATEDIFF('minute', [Arrival_DateTime], [Triage_DateTime]))

// v2 Triage MoM
[v2 Triage Last Month] / [v2 Triage Prev Month] - 1
```
```sql
// v2 Door to Treatment (min)
AVG(DATEDIFF('minute', [Arrival_DateTime], [Treatment_Start_DateTime]))

// v2 Door to Treatment Median
MEDIAN(DATEDIFF('minute', [Arrival_DateTime], [Treatment_Start_DateTime]))
```
```sql
// v2 Delay > 4h %
AVG(IIF([Treatment_Delay_Minutes] > 240, 1, 0))

// v2 Long Waits Count
SUM(IIF([Treatment_Delay_Minutes] > 240, 1, 0))

// v2 LongWait MoM — in pp
([v2 LongWait Last Month] - [v2 LongWait Prev Month]) * 100
```
```sql
// v2 Complaint Rate
AVG(INT([Complaint_Flag]))

// v2 Complaints Count
SUM(INT([Complaint_Flag]))
```

**Charts:**
- **Door to treatment vs network average:** each hospital's deviation from the network average (diverging bar)
  ```sql
  // v2 Network Door to Treatment — network average, not affected by the hospital filter
  AVG({FIXED YEAR([Arrival_DateTime]) : AVG(DATEDIFF('minute', [Arrival_DateTime], [Treatment_Start_DateTime]))})

  // v2 Door to Treatment vs Network
  [v2 Door to Treatment (min)] - [v2 Network Door to Treatment]

  // v2 vs Network Sign — color: red = slower, blue = faster
  IF [v2 Door to Treatment vs Network] > 0 THEN "Slower than network" ELSE "Faster than network" END
  ```
- **Treatment delay by severity level:** dots = hospitals, reference line = average
- **Satisfaction by treatment delay:** bars (visits) + line (satisfaction) by delay band
  ```sql
  // v2 Delay Band
  IF [Treatment_Delay_Minutes] < 30 THEN "1. <30 min"
  ELSEIF [Treatment_Delay_Minutes] < 60 THEN "2. 30-60 min"
  ELSEIF [Treatment_Delay_Minutes] < 120 THEN "3. 1-2 h"
  ELSEIF [Treatment_Delay_Minutes] < 240 THEN "4. 2-4 h"
  ELSE "5. >4 h" END
  ```
- **Treatment delay by payer** and **by season:** horizontal bars

---

### Dashboard 3 — Workforce, Capacity & Readiness

**Goal:** connect staff and bed pressure with outcomes and finances, and compare 2025 with 2024.

![Workforce, Capacity & Readiness](screenshots/03_workforce_capacity_readiness.png)

**KPI cards:** Bed occupancy · Burnout index · Overtime per shift · Net result

```sql
// v2 Peak Occupancy — caption "highest hospital-month"
MAX([Bed_Occupancy_Rate])

// v2 Occupancy Last Month — by financial month
AVG(IF [v2 Fin Month] = [v2 Fin Last Month] THEN [Bed_Occupancy_Rate] END)

// v2 Occupancy MoM — in pp
([v2 Occupancy Last Month] - [v2 Occupancy Prev Month]) * 100
```
```sql
// v2 Burnout Last Month — by shift month
AVG(IF DATETRUNC('month', [Shift_Date]) = [v2 Staff Last Month] THEN [Burnout_Risk_Index] END)

// v2 Burnout Band — color of the overtime bars
IF [Burnout Index Avg] >= 0.75 THEN "Critical (>=0.75)"
ELSEIF [Burnout Index Avg] >= 0.55 THEN "Elevated"
ELSE "Healthy" END
```
```sql
// v2 Overtime per Shift (h)
AVG([Overtime_Hours])

// v2 Overtime Total (h)
SUM([Overtime_Hours])

// v2 Absences per Shift
AVG([Staff_Absence_Count])
```
```sql
// v2 Net Result (GBP M)
(SUM([Revenue]) - SUM([Operational_Cost])) / 1000000

// v2 Revenue (GBP M)
SUM([Revenue]) / 1000000

// v2 Net Last Month
(SUM(IF [v2 Fin Month] = [v2 Fin Last Month] THEN [Revenue] END)
 - SUM(IF [v2 Fin Month] = [v2 Fin Last Month] THEN [Operational_Cost] END)) / 1000000

// v2 Net Result Sign — color: Loss / Surplus
IF [v2 Net Result (GBP M)] < 0 THEN "Loss" ELSE "Surplus" END
```

**Charts:**
- **Staff burnout vs readmission rate:** scatter: bubble = hospital, size = visits, dashed lines = thresholds (burnout 0.75, readmission 20%)
- **Average and peak bed occupancy:** bar = average occupancy, dot = busiest month, dashed line = 85%
- **Treatment delay: 2024 vs 2025:** dumbbell chart: grey dot = 2024, colored dot = 2025
  ```sql
  // v2 Delay 2024 / v2 Delay 2025 — FIXED by hospital so both years sit on the same row
  AVG({FIXED [Hospital_Name] : AVG(IF YEAR([Arrival_DateTime]) = 2024 THEN [Treatment_Delay_Minutes] END)})
  AVG({FIXED [Hospital_Name] : AVG(IF YEAR([Arrival_DateTime]) = 2025 THEN [Treatment_Delay_Minutes] END)})

  // v2 Delay YoY %
  [v2 Delay 2025] / [v2 Delay 2024] - 1

  // v2 Delay YoY Direction
  IF [v2 Delay YoY %] > 0 THEN "Slower in 2025" ELSE "Faster in 2025" END
  ```
- **Overtime per shift by hospital:** colored by `v2 Burnout Band`
- **Net financial result by hospital:** colored by `v2 Net Result Sign`

---

## 💡 Key findings (Key insights panel)

- **Readmission is the main problem:** 17.0% vs the NHS target of 11%; the gap between hospital types is 10× (33.1% vs 3.4%).
- **Sandwell General** is the outlier on every measure: highest readmission (33.1%) and mortality (6.1%), lowest satisfaction (28.9), highest burnout (0.96), bed occupancy up to 102%.
- **The bottleneck is triage → treatment:** about ¾ of the wait happens after triage. Door to treatment varies about 5× across hospitals (~43 min vs ~227 min).
- **Waiting drives experience:** satisfaction falls from 75 (under 30 min) to 40 (over 4 h); complaints rise from 3% to 20%.
- **Staff burnout is the strongest predictor of readmissions** (r = 0.92 at hospital-month level).
- **Seasonality:** January–March brings +53% visits and ~78% bed occupancy vs 46% in the rest of the year; winter adds ~23 minutes to treatment delay.

**Recommendations:**
1. Sandwell recovery plan: move staff from low-burnout sites, fast-track severity 1–2.
2. Network standard: door to treatment ≤ 60 min; track the share of waits over 2 h.
3. Winter plan from 1 December: 85% occupancy as the escalation trigger; flex rotas for 08:00–12:00.
4. Use burnout ≥ 0.75 as an early warning for readmissions.
5. Review the funding model of rural sites running at a loss.

---

## 📁 Files

- [`Code Blue Patient Flow Dashboard.twbx`](Code%20Blue%20Patient%20Flow%20Dashboard.twbx): packaged Tableau workbook (opens in Tableau Public / Desktop)
- [`screenshots/`](screenshots/): dashboard screenshots
