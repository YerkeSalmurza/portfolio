# 🏦 Customer Activity Monitor

A one-page dashboard for monitoring a bank's active client base (SME / Corporate): how many clients are active, what drives the base up or down, and which products they use.

> Synthetic dataset generated for portfolio purposes. The calculation logic mirrors a production banking report.

📊 **[Live Dashboard (Tableau Public) →](https://public.tableau.com/app/profile/yerke.salmurza/viz/CustomerActivityMonitor/CustomerActivityMonitor)**

**Stack:** `Tableau` `LOD Expressions` `Table Calculations` `Parameters` `Excel`

---

## 📋 Layout

**Header:**
- **day / month** switch: parameter `P | WF Period` (Daily / Monthly), flips every chart between the daily and month-end view
- Month picker: parameter `P | Month`
- Filters: **Region**, **Business Block**, **Segment**
- ⓘ icon: tooltip with the definition of an active client and the movement categories

**Blocks:**
1. **KPI cards:** Active Clients, Inflow, Net Change, Outflow, each compared with the previous working day and the previous month
2. **Active clients:** trend of the client base (by day or by month end)
3. **Net change:** net change of the base per period
4. **Client movement:** waterfall: start of period → movement categories → end of period
5. **Inflow & outflow:** inflow and outflow by period
6. **Monthly client movement:** matrix of movement categories by month
7. **Product penetration:** share of active clients holding each product

**Client movement categories:**
| Category | Type | Definition |
|---|---|---|
| New Active | Inflow | Onboarded within the last 90 days and active for the first time |
| Reactivated | Inflow | Existing client who became active again |
| Returned | Inflow | Client who had left the base and came back as active |
| Went Dormant | Outflow | Still a client, but no longer active |
| Churned | Outflow | Active client who left the client base |

> A client is active on a date if they meet at least one activity criterion: a meaningful account balance, an outstanding loan, a service package, regular transactions, or trade finance / FX / guarantee services.

---

## 📸 Screenshots

**Day mode:** latest day of the selected month vs the previous working day

![Daily view](screenshots/01_daily_view.png)

**Month mode:** selected month end vs the previous month end

![Monthly view](screenshots/02_monthly_view.png)

---

## 🗂️ Data source

Excel file `Active Clients Portfolio Data.xlsx` → sheet `Data` → Tableau Extract (.hyper).

A single flat table; the dashboard blocks are separated by the `BLOCK_NAME` field:

| Field | Description |
|---|---|
| `REPORT_DATE`, `IS_MONTH_END` | Snapshot date and month-end flag |
| `REGION`, `BUSINESS_BLOCK`, `SEGMENT` | Filter dimensions |
| `ACT1` | Active clients on the date |
| `BRAND_NEW`, `AWOKE`, `REANIM` | Inflow: New Active, Reactivated, Returned |
| `ASLEEP`, `GONE` | Outflow: Went Dormant, Churned |
| `DELTA` | Net change |
| `METRIC`, `VAL` | Metric / value (products, movement categories) |
| `WF_PERIOD`, `WF_D0`, `WF_D1`, `WF_ORDER`, `WF_VAL` | Waterfall: period (DAY / MON), start and end dates, step order, value |
| `LOAD_DTTM` | Data load timestamp |

---

## 📐 Calculated fields

Fields are grouped by prefix: `DT` dates, `KPI` cards, `WFS` waterfall, `MOV` movement, `PR` products.

### Anchor dates (DT)

All calculations start from the month selected in `P | Month`. FIXED LODs find the last day of that month, the previous working day and the previous month end.

```sql
// DT | MaxDate — last available day of the selected month
{ FIXED : MAX(IF DATE(DATETRUNC('month', [REPORT_DATE])) = [P | Month] THEN [REPORT_DATE] END) }
```
```sql
// DT | PrevDate — previous working day
{ FIXED : MAX(IF [REPORT_DATE] < [DT | MaxDate] THEN [REPORT_DATE] END) }
```
```sql
// DT | PrevMonthEnd — last day of the previous month
{ FIXED : MAX(IF [REPORT_DATE] < DATETRUNC('month', [DT | MaxDate]) THEN [REPORT_DATE] END) }
```
```sql
// DT | WF Month — monthly waterfall row for the selected month
{ FIXED : MAX(IF [WF_PERIOD] = 'MON' AND DATETRUNC('month', [WF_D1]) = DATETRUNC('month', [DT | MaxDate]) THEN [WF_D1] END) }
```

---

### KPI cards

**Active Clients**
```sql
// KPI | AC
SUM(IF [REPORT_DATE] = [DT | MaxDate] THEN [ACT1] END)

// KPI | AC PD — previous day
SUM(IF [REPORT_DATE] = [DT | PrevDate] THEN [ACT1] END)

// KPI | AC DoD / AC DoD %
ZN([KPI | AC]) - ZN([KPI | AC PD])
([KPI | AC] - [KPI | AC PD]) / [KPI | AC PD]

// KPI | AC PM / AC MoM / AC MoM %
SUM(IF [REPORT_DATE] = [DT | PrevMonthEnd] THEN [ACT1] END)
[KPI | AC] - [KPI | AC PM]
([KPI | AC] - [KPI | AC PM]) / [KPI | AC PM]
```

**Inflow:** the daily value comes from the inflow fields, the month-to-date value from the waterfall
```sql
// KPI | IN
SUM(IF [REPORT_DATE] = [DT | MaxDate]
    THEN ZN([BRAND_NEW]) + ZN([AWOKE]) + ZN([REANIM]) END)

// KPI | IN DoD %
IF ZN([KPI | IN PD]) <> 0 THEN [KPI | IN DoD] / [KPI | IN PD] END

// KPI | IN MTD
SUM(IF [BLOCK_NAME] = 'Waterfall' AND [WF_PERIOD] = 'MON' AND [WF_D1] = [DT | WF Month]
       AND [MOV | Group M] = 'Inflow' THEN [WF_VAL] END)

// KPI | IN MoM %
[KPI | IN MoM] / [KPI | IN PMon]
```

**Outflow:** the denominator uses ABS because outflow is stored as a negative number
```sql
// KPI | OUT
SUM(IF [REPORT_DATE] = [DT | MaxDate] THEN ZN([ASLEEP]) + ZN([GONE]) END)

// KPI | OUT DoD %
IF ZN([KPI | OUT PD]) <> 0 THEN [KPI | OUT DoD] / ABS([KPI | OUT PD]) END

// KPI | OUT MoM %
[KPI | OUT MoM] / ABS([KPI | OUT PMon])
```

**Net Change**
```sql
// KPI | NET
ZN([KPI | IN]) + ZN([KPI | OUT])

// KPI | NET MTD
ZN([KPI | IN MTD]) + ZN([KPI | OUT MTD])
```

▲/▼ arrows are separate fields so each can have its own color:
```sql
// KPI | AC DoD Arrow Up
IF [KPI | AC DoD] > 0 THEN "▲" END

// KPI | AC DoD Arrow Down
IF [KPI | AC DoD] < 0 THEN "▼" END
```

---

### day / month switch

The toggle button is a separate sheet, `Toggle | Period`; the active half is highlighted.
```sql
// Mode | Label
IF [WF_PERIOD] = 'DAY' THEN 'Daily' ELSEIF [WF_PERIOD] = 'MON' THEN 'Monthly' END

// Mode | Active — button color
IF [Mode | Label] = [P | WF Period] THEN 'On' ELSE 'Off' END

// Mode | Text On / Text Off — label (white on the active half, dark on the inactive one)
IF [Mode | Label] = [P | WF Period] THEN
    IF [Mode | Label] = 'Daily' THEN 'day' ELSE 'month' END
END
```

The daily and monthly versions of each chart sit in one container; each one's visibility is driven by a boolean field (dynamic zone visibility):
```sql
// AC | Show Daily
[P | WF Period] = 'Daily'

// AC | Show Monthly
[P | WF Period] = 'Monthly'
```

---

### Active clients / Net change

```sql
// MON | AC — client base at month end
SUM(IF [IS_MONTH_END] = 1 THEN [ACT1] END)

// MON | Color — the selected month is highlighted in blue
IF LAST() = 0 THEN "Cur" ELSE "Prev" END

// AC | Up Down — dot color on the daily line (up / down vs the previous day)
IF SUM([ACT1]) - LOOKUP(SUM([ACT1]), -1) < 0 THEN 'Down'
ELSEIF SUM([ACT1]) - LOOKUP(SUM([ACT1]), -1) >= 0 THEN 'Up'
END

// DYN | Delta Sign
IF SUM([DELTA]) < 0 THEN "Neg" ELSE "Pos" END

// DELTA | M — monthly change: end of period minus start
IF [WF_PERIOD] = 'MON' AND [WF_ORDER] = 9 THEN [WF_VAL]
ELSEIF [WF_PERIOD] = 'MON' AND [WF_ORDER] = 1 THEN -[WF_VAL] END
```

---

### Client movement — waterfall built with table calculations

The waterfall is a Gantt bar: `WFS | Pos` sets the position and `WFS | Size` sets the bar length. The start and end columns (AC Start / AC End) are deliberately truncated to 3× the largest flow; otherwise a 30K base would visually dwarf movements of a few hundred clients.

```sql
// WFS | Period Key
CASE [P | WF Period] WHEN 'Daily' THEN 'DAY' WHEN 'Monthly' THEN 'MON' END

// WFS | Sel D1 — end date of the waterfall step
IF [WFS | Period Key] = 'DAY'
THEN { FIXED : MAX(IF [WF_PERIOD]='DAY' AND [WF_D1] <= DATE([DT | MaxDate]) THEN [WF_D1] END) }
ELSE { FIXED : MAX(IF [WF_PERIOD]='MON' AND DATETRUNC('month',[WF_D1]) = [P | Month] THEN [WF_D1] END) }
END

// WFS | Filter
[WF_PERIOD] = [WFS | Period Key] AND [WF_D1] = [WFS | Sel D1]
```
```sql
// WFS | Value
SUM([WF_VAL])

// WFS | Max Flow — largest flow, excluding the start and end columns
WINDOW_MAX(IF FIRST() <> 0 AND LAST() <> 0 THEN ABS([WFS | Value]) END)

// WFS | Base
IF FIRST() = 0 THEN 3 * MAX(ZN([WFS | Max Flow]), 1) + MAX([WFS | Value] - LOOKUP([WFS | Value], LAST()), 0)
ELSEIF LAST() = 0 THEN 3 * MAX(ZN([WFS | Max Flow]), 1) + MAX([WFS | Value] - LOOKUP([WFS | Value], FIRST()), 0)
ELSE [WFS | Value]
END

// WFS | Pos
IF LAST() = 0 THEN [WFS | Base] ELSE RUNNING_SUM([WFS | Base]) END

// WFS | Size
-[WFS | Base]

// WFS | Color
IF FIRST() = 0 OR LAST() = 0 THEN 'AC'
ELSEIF [WFS | Value] >= 0 THEN 'Up' ELSE 'Down' END
```
```sql
// WFS | Order
CASE [METRIC]
WHEN 'AC Start' THEN 1  WHEN 'Churned' THEN 2  WHEN 'Returned' THEN 3
WHEN 'Reactivated' THEN 4  WHEN 'Went Dormant' THEN 5  WHEN 'New Active' THEN 6
WHEN 'Transfer In' THEN 7  WHEN 'Transfer Out' THEN 8  WHEN 'AC End' THEN 9
END

// WFS | Show — hide zero steps and transfers in day mode
IF [WFS | Period Key] = 'DAY' AND (MIN([WF_ORDER]) = 7 OR MIN([WF_ORDER]) = 8) THEN NULL
ELSEIF SUM([WF_VAL]) <> 0 OR MIN([WF_ORDER]) = 1 OR MIN([WF_ORDER]) = 9 THEN 'Yes'
END

// WFS | Header — start and end column labels with the date
CASE [METRIC]
WHEN 'AC Start' THEN 'AC on ' + [WFS | D0 Short]
WHEN 'AC End'   THEN 'AC on ' + [WFS | D1 Short]
ELSE [METRIC]
END

// WFS | Label
IF FIRST() = 0 OR LAST() = 0 THEN [WFS | Num Text]
ELSEIF [WFS | Value] > 0 THEN '+' + [WFS | Num Text]
ELSEIF [WFS | Value] < 0 THEN '-' + [WFS | Num Text]
ELSE '0'
END

// WFS | Num Text — thousands separator in a string label
IF ABS([WFS | Value]) >= 1000
THEN STR(INT(ABS([WFS | Value]) / 1000)) + ',' + RIGHT('00' + STR(INT(ABS([WFS | Value])) % 1000), 3)
ELSE STR(INT(ABS([WFS | Value])))
END
```

---

### Inflow & outflow / Monthly client movement

```sql
// MOV | Group — daily categories
IF [METRIC] = 'New Active' OR [METRIC] = 'Reactivated' OR [METRIC] = 'Returned' THEN 'Inflow'
ELSEIF [METRIC] = 'Went Dormant' OR [METRIC] = 'Churned' THEN 'Outflow'
END

// MOV | Group M — monthly categories (by waterfall step order)
CASE [WF_ORDER]
    WHEN 3 THEN 'Inflow' WHEN 4 THEN 'Inflow' WHEN 6 THEN 'Inflow' WHEN 7 THEN 'Inflow'
    WHEN 2 THEN 'Outflow' WHEN 5 THEN 'Outflow' WHEN 8 THEN 'Outflow'
END

// MOV | Flow
SUM(IF NOT ISNULL([MOV | Group]) THEN [VAL] END)
```

---

### Product penetration

The share is calculated against the `Total Active` row via `WINDOW_MAX`. The grey track is a helper measure, `PR | Track` = 1.0, on a dual axis.

```sql
// PR | D1 / PR | D0 — comparison dates depend on the day / month mode
IF [P | WF Period] = 'Daily'
THEN { FIXED : MAX(IF DATE([REPORT_DATE]) <= DATE([DT | MaxDate]) THEN DATE([REPORT_DATE]) END) }
ELSE { FIXED : MAX(IF [IS_MONTH_END] = 1
                   AND DATETRUNC('month', DATE([REPORT_DATE])) = [P | Month]
                   THEN DATE([REPORT_DATE]) END) }
END

// PR | Value / PR | Prev / PR | Change
SUM(IF DATE([REPORT_DATE]) = [PR | D1] THEN [VAL] END)
SUM(IF DATE([REPORT_DATE]) = [PR | D0] THEN [VAL] END)
ZN([PR | Value]) - ZN([PR | Prev])

// PR | Share — penetration = clients with the product / all active clients
[PR | Value] / WINDOW_MAX([PR | Value])

// PR | Fill2 / PR | Track — blue fill and grey track (excluding the Total Active row)
IF ATTR([METRIC]) = 'Total Active' THEN NULL ELSE [PR | Share] END
IF ATTR([METRIC]) = 'Total Active' THEN NULL ELSE 1.0 END
```

---

## 📁 Files

- [`Customer Activity Monitor.twbx`](Customer%20Activity%20Monitor.twbx): packaged Tableau workbook
- [`screenshots/`](screenshots/): screenshots in day and month mode
