# 🚑 Code Blue — Emergency Operations & Patient Flow Analytics

Дашборд по работе приёмных отделений 11 больниц (NHS и частные): поток пациентов, узкие места от входа до начала лечения, загрузка коек, выгорание персонала и финансовый результат.

> Выполнен в рамках **FP20 Analytics Challenge 38** (май–июнь 2026). Датасет — синтетический, предоставлен организаторами.

📊 **[Live Dashboard (Tableau Public) →](https://public.tableau.com/app/profile/yerke.salmurza/viz/CodeBlueEmergencyOperationsPatientFlowAnalytics/PatientFlowOverview)**

**Стек:** `Tableau` `LOD Expressions` `Table Calculations` `Excel`

---

## 📋 Общая структура

**Дашборды (3 шт., 1920×1080):**
1. **Patient Flow Overview** — общая картина: визиты, ожидание, длительность пребывания, качество помощи
2. **Patient Flow & Bottlenecks** — где теряется время: вход → триаж → лечение
3. **Workforce, Capacity & Readiness** — койки, персонал, динамика год к году, финансы

**На каждой странице:**
- Глобальные фильтры: **Year**, **Region**, **Hospital Type**, **Hospital**
- KPI-карточки: значение + сравнение последнего месяца с предыдущим (▲/▼) + спарклайн по месяцам
- Кнопка **💡 Key insights** — всплывающая панель (show/hide container) с выводами и рекомендациями
- Каждый график работает как фильтр (dashboard filter actions — 15 шт.)
- Подзаголовок у каждого графика объясняет, как его читать («bars = visits · line = avg occupancy · click a month to filter»)

---

## 🗂️ Источник данных

Excel-файл `Code Blue — Emergency Operations & Patient Flow Analytics_C38.xlsx` (11 листов, ~32.6K строк) → Tableau Extract (.hyper).

**Факт-таблицы:**
- `Fact_Patient_Visits` — визиты: время прибытия, триажа, начала лечения, ожидание, задержка, LOS, исходы, удовлетворённость, жалобы
- `Fact_Staffing` — смены: сверхурочные, отсутствия, индекс выгорания
- `Fact_Financials` — помесячно по больницам: выручка, операционные расходы, загрузка коек, маржа

**Справочники:** `Dim_Date`, `Dim_Hospital`, `Dim_Department`, `Dim_Doctor`, `Dim_Diagnosis`, `Dim_Patient`, `Dim_Region`

---

## 🔗 Модель данных (Relationships)

Логическая модель на relationships (не joins) — каждая факт-таблица агрегируется на своём уровне детализации.

| Факт | Справочник | Условие |
|---|---|---|
| Fact_Patient_Visits | Dim_Date | `DATE([Arrival_DateTime]) = [Full_Date]` |
| Fact_Staffing | Dim_Date | `[Shift_Date] = [Full_Date]` |
| Fact_Financials | Dim_Date | `INT([Year]) * 10000 + INT([Month]) * 100 + 1 = [Date_Key]` |
| Fact_Patient_Visits, Fact_Staffing, Fact_Financials | Dim_Hospital | `[Hospital_Name]` |
| Fact_Patient_Visits, Fact_Staffing | Dim_Department | `[Department_ID]` |
| Fact_Patient_Visits | Dim_Doctor / Dim_Diagnosis / Dim_Patient | `[Doctor_ID]` / `[Diagnosis_Category] = [Diagnosis_ID]` / `[Patient_ID]` |

> `Fact_Financials` хранится на уровне «год + месяц», поэтому ключ даты собирается вычисляемым выражением прямо в relationship.

---

## 📐 Вычисляемые поля

### Логика «последний месяц vs предыдущий» (для всех KPI-карточек)

Последний месяц определяется внутри выбранного года через FIXED LOD — карточки корректно работают при любом значении фильтра Year.

```sql
// Last Month
{FIXED YEAR([Arrival_DateTime]) : MAX(DATETRUNC('month', [Arrival_DateTime]))}
```
```sql
// Prev Month
DATEADD('month', -1, [Last Month])
```

Для смен и финансов — аналогичные якоря:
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

Стрелки ▲/▼ — два отдельных поля, чтобы раскрасить их разными цветами:
```sql
// Visits MoM Arrow Up
IF [Visits MoM %] > 0 THEN "▲" END

// Visits MoM Arrow Down
IF [Visits MoM %] < 0 THEN "▼" END
```

---

### Дашборд 1 — Patient Flow Overview

**Цель:** общий уровень нагрузки и качества помощи, сезонность, проблемные больницы.

![Patient Flow Overview](screenshots/01_patient_flow_overview.png)

**KPI-карточки:** Patient visits · Avg wait · Avg length of stay · Satisfaction · Mortality rate · 30-day readmission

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

// Median Wait Field — подпись под KPI: медиана показывает, что среднее «тянут» длинные ожидания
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

// Satisfaction MoM — разница в пунктах, а не %
[Satisfaction Last Month] - [Satisfaction Prev Month]
```
```sql
// Mortality Rate
AVG(INT([Mortality_Flag]))

// Deaths
SUM(INT([Mortality_Flag]))

// Mortality MoM pp — изменение в процентных пунктах
([Mortality Last Month] - [Mortality Prev Month]) * 100
```
```sql
// Readmission Rate
AVG(INT([Readmission_30_Days_Flag]))

// Readmission vs Target — подсветка относительно цели NHS 11%
IF [Readmission Rate] >= 0.11 THEN "Above target" ELSE "On target" END

// Readmission MoM pp
([Readmission Last Month] - [Readmission Prev Month]) * 100
```

**Графики:**
- **Monthly visits and bed occupancy** — столбцы (визиты) + линия (средняя загрузка коек), пунктир — цель 85%
- **Arrivals by hour and day of week** — heatmap
  ```sql
  // Arrival Hour
  DATEPART('hour', [Arrival_DateTime])
  ```
- **30-day readmission by hospital type** — оранжевым выделены типы выше цели NHS (`Readmission vs Target`)
- **Time to treatment by department** — stacked bar: ожидание + задержка лечения
  ```sql
  // Avg Treatment Delay
  AVG([Treatment_Delay_Minutes])

  // Avg Time to Treatment
  [Avg Wait Minutes] + [Avg Treatment Delay]
  ```
- **Quality measures by hospital** — highlight table по 5 метрикам, отсортирован по readmission. Столбцы-заголовки — служебные поля `MIN(1)` (`Readmission, %`, `Satisfaction`, `Mortality, %`, `Bed occupancy, %`, `Burnout index`), значения выводятся в тексте метки.
  ```sql
  // Bed Occupancy Rate Avg
  AVG([Bed_Occupancy_Rate])

  // Burnout Index Avg
  AVG([Burnout_Risk_Index])
  ```

---

### Дашборд 2 — Patient Flow & Bottlenecks

**Цель:** найти, на каком этапе (вход → триаж → лечение) теряется время и как ожидание влияет на опыт пациента.

![Patient Flow & Bottlenecks](screenshots/02_patient_flow_bottlenecks.png)

**KPI-карточки:** Door to triage · Door to treatment · Long waits (> 4 ч) · Complaints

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

// v2 LongWait MoM — в п.п.
([v2 LongWait Last Month] - [v2 LongWait Prev Month]) * 100
```
```sql
// v2 Complaint Rate
AVG(INT([Complaint_Flag]))

// v2 Complaints Count
SUM(INT([Complaint_Flag]))
```

**Графики:**
- **Door to treatment vs network average** — отклонение больницы от среднего по сети (diverging bar)
  ```sql
  // v2 Network Door to Treatment — среднее по сети, не зависит от фильтра больницы
  AVG({FIXED YEAR([Arrival_DateTime]) : AVG(DATEDIFF('minute', [Arrival_DateTime], [Treatment_Start_DateTime]))})

  // v2 Door to Treatment vs Network
  [v2 Door to Treatment (min)] - [v2 Network Door to Treatment]

  // v2 vs Network Sign — цвет: красный = медленнее, синий = быстрее
  IF [v2 Door to Treatment vs Network] > 0 THEN "Slower than network" ELSE "Faster than network" END
  ```
- **Treatment delay by severity level** — точки = больницы, reference line = среднее
- **Satisfaction by treatment delay** — столбцы (визиты) + линия (удовлетворённость) по корзинам задержки
  ```sql
  // v2 Delay Band
  IF [Treatment_Delay_Minutes] < 30 THEN "1. <30 min"
  ELSEIF [Treatment_Delay_Minutes] < 60 THEN "2. 30-60 min"
  ELSEIF [Treatment_Delay_Minutes] < 120 THEN "3. 1-2 h"
  ELSEIF [Treatment_Delay_Minutes] < 240 THEN "4. 2-4 h"
  ELSE "5. >4 h" END
  ```
- **Treatment delay by payer** и **by season** — горизонтальные столбцы

---

### Дашборд 3 — Workforce, Capacity & Readiness

**Цель:** связать нагрузку на персонал и койки с исходами и финансами, сравнить 2025 с 2024.

![Workforce, Capacity & Readiness](screenshots/03_workforce_capacity_readiness.png)

**KPI-карточки:** Bed occupancy · Burnout index · Overtime per shift · Net result

```sql
// v2 Peak Occupancy — подпись «highest hospital-month»
MAX([Bed_Occupancy_Rate])

// v2 Occupancy Last Month — по финансовому месяцу
AVG(IF [v2 Fin Month] = [v2 Fin Last Month] THEN [Bed_Occupancy_Rate] END)

// v2 Occupancy MoM — в п.п.
([v2 Occupancy Last Month] - [v2 Occupancy Prev Month]) * 100
```
```sql
// v2 Burnout Last Month — по месяцу смены
AVG(IF DATETRUNC('month', [Shift_Date]) = [v2 Staff Last Month] THEN [Burnout_Risk_Index] END)

// v2 Burnout Band — раскраска баров overtime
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

// v2 Net Result Sign — цвет: Loss / Surplus
IF [v2 Net Result (GBP M)] < 0 THEN "Loss" ELSE "Surplus" END
```

**Графики:**
- **Staff burnout vs readmission rate** — scatter: пузырь = больница, размер = визиты, пунктиры — пороги (burnout 0.75, readmission 20%)
- **Average and peak bed occupancy** — бар = средняя загрузка, точка = пиковый месяц, пунктир — 85%
- **Treatment delay: 2024 vs 2025** — dumbbell chart: серая точка — 2024, цветная — 2025
  ```sql
  // v2 Delay 2024 / v2 Delay 2025 — FIXED по больнице, чтобы оба года были в одной строке
  AVG({FIXED [Hospital_Name] : AVG(IF YEAR([Arrival_DateTime]) = 2024 THEN [Treatment_Delay_Minutes] END)})
  AVG({FIXED [Hospital_Name] : AVG(IF YEAR([Arrival_DateTime]) = 2025 THEN [Treatment_Delay_Minutes] END)})

  // v2 Delay YoY %
  [v2 Delay 2025] / [v2 Delay 2024] - 1

  // v2 Delay YoY Direction
  IF [v2 Delay YoY %] > 0 THEN "Slower in 2025" ELSE "Faster in 2025" END
  ```
- **Overtime per shift by hospital** — цвет по `v2 Burnout Band`
- **Net financial result by hospital** — цвет по `v2 Net Result Sign`

---

## 💡 Ключевые выводы (панель Key insights)

- **Readmission — главная проблема:** 17.0% при цели NHS 11%; разрыв между типами больниц — 10× (33.1% vs 3.4%).
- **Sandwell General** — аутлайер по всем метрикам: худшие readmission (33.1%), mortality (6.1%), satisfaction (28.9), burnout (0.96), загрузка коек до 102%.
- **Узкое место — этап триаж → лечение:** ~¾ ожидания приходится на время после триажа. Door to treatment различается в ~5 раз (~43 мин vs ~227 мин).
- **Ожидание бьёт по опыту пациента:** satisfaction падает с 75 (< 30 мин) до 40 (> 4 ч), доля жалоб растёт с 3% до 20%.
- **Выгорание персонала — сильнейший предиктор readmission** (r = 0.92 на уровне больница-месяц).
- **Сезонность:** январь–март — +53% визитов и ~78% загрузки коек против 46% в остальные месяцы; зима добавляет ~23 мин к задержке лечения.

**Рекомендации:**
1. План восстановления для Sandwell: перераспределить персонал из больниц с низким выгоранием, fast-track для severity 1–2.
2. Сетевой стандарт: door to treatment ≤ 60 мин; отслеживать долю ожиданий > 2 ч.
3. Зимний план с 1 декабря: 85% загрузки — триггер эскалации; гибкие смены на 08:00–12:00.
4. Burnout ≥ 0.75 — ранний сигнал роста readmission.
5. Пересмотреть модель финансирования сельских больниц, работающих в убыток.

---

## 📁 Файлы

- [`Code Blue Patient Flow Dashboard.twbx`](Code%20Blue%20Patient%20Flow%20Dashboard.twbx) — упакованная книга Tableau (открывается в Tableau Public / Desktop)
- [`screenshots/`](screenshots/) — скриншоты дашбордов
