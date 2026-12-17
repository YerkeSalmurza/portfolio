# 💼 Product P&L Dashboard

Monthly product economics of a digital wallet: users, payment volume, revenue, costs and contribution margin for four products (Merchant QR, Bill Pay, Mobile Top-up, Remittance), from the acquisition funnel down to EBITDA.

📊 **[Live Dashboard →](https://app.powerbi.com/view?r=eyJrIjoiYmQ2MTk4YTgtODdlMy00MTg4LWE2NzQtMzA2N2RhZjVmZDlkIiwidCI6IjFjYTAzN2MwLTdjOGUtNDM5MS05YThiLTM0ZDMxMzdmN2EwNyJ9)**

🔒 Synthetic dataset (USD, Jan 2025 – Dec 2026) generated with Python (`data/generate_dataset.py`) on real fintech business logic. DAX measures and data model available on GitHub.

**Stack:** `Power BI` `DAX` `Power Query` `Python` `Excel`

---

## 🎯 Goal

Product managers and finance need one report that shows **whether growth is profitable**, not only whether it is happening:

1. How fast do users, payment volume (GMV) and revenue grow year over year?
2. How much of gross revenue is left after **processing cost** and **cashback & promo** (contribution margin), and which product earns or loses money?
3. How well does the funnel convert: sign-up → KYC → first payment, and how do monthly cohorts activate over time?
4. A full **P&L statement** by month (acquisition, activation, engagement, retention, volume, unit economics, operating P&L) that can be filtered by product.

---

## 💡 Key Findings (FY 2026 vs FY 2025)

- **Growth is strong and profitable.** Monthly active users reached **800.2K (+36.0%)**, GMV **$1.37B (+66.7%)** and gross revenue **$17.40M (+66.0%)**. Contribution margin grew faster than revenue: **$5.90M (+120.7%)**, and CM % rose to **33.9% (+8.4 pp)**.
- **Where revenue goes:** of $17.40M gross revenue, $6.94M (40%) is processing cost and $4.56M (26%) is cashback & promo.
- **Merchant QR turned profitable.** Its CM % moved from **−8% to +13%** as the launch cashback campaign faded. It is still the product with the lowest margin, but it brings the largest share of revenue and transactions, so every point of margin here matters most.
- **Bill Pay (58%), Mobile Top-up (50%) and Remittance (47%)** keep stable margins, close to last year.
- **The funnel loses most users before the first payment:** 992K sign-ups → 754K KYC verified (76%) → 362K first payers (**36.4%** of sign-ups).
- **The March 2026 paid campaign brought volume, not quality.** Sign-ups jumped to 103.7K (the year's peak), but the KYC pass rate fell to 69.5% (lowest of the year) and the March cohort activated worst: **44% paid by M6** vs 52–56% for other cohorts. Paid acquisition should be judged on cost per paying user, not cost per sign-up.
- **Engagement keeps growing:** transactions per active user rose from 7.0 in January to 9.7 in December 2026.

---

## 📸 Dashboard Pages

### 1. Overview
Period slicer (year) in the header. Five KPI cards with YoY change (MAU, GMV, Gross revenue, Contribution margin, CM %), a waterfall *from revenue to contribution margin*, CM % by product (prior vs selected year), the acquisition funnel, gross revenue by product by month, CM % by month (selected vs prior year) and a cohort heatmap of first-payment conversion (M0…M6).

![Overview](screenshots/01_overview.png)

### 2. P&L Statement
Matrix with P&L blocks as rows and months as columns, plus full-year, prior-year and YoY columns. Filters: Period and Product. Rules: users = last month of the period, flows = sum, ratios = period total ÷ period total. Costs are shown as negative numbers; YoY is green or red depending on whether a lower value is better for that line.

![P&L statement](screenshots/02_pl_statement.png)

---

## 🔄 Data and Power Query

The dataset is in **long format**: one row = month × metric × product × cohort age → value. This keeps the model small and lets one measure read any metric with a filter on `raw_data[Metric]`.

| Table | Source | Description |
|---|---|---|
| `raw_data` | `Wallet P&L Dataset 2025-2026.xlsx` | Fact table: `Month`, `Metric`, `Product`, `CohortAge`, `Value` |
| `dim_product` | same workbook | Products with sort order, target take rate and typical ticket |
| `dim_pnl_lines` | same workbook | Row dictionary of the P&L matrix: section, line, metric key, product, cohort age, number format, "lower is better" and total flags |
| `Calendar` | DAX | 2025-01-01 … 2026-12-31 |
| `WF Step`, `Funnel Step`, `PL Columns` | DAX `DATATABLE` | Helper tables for the waterfall, the funnel and the matrix columns |

`data/generate_dataset.py` builds the dataset with seasonality, noise and two business events: a **processing outage in Aug 2025** (fewer transactions, higher fraud and churn after it) and a **paid acquisition campaign in Mar 2026** (more sign-ups, weaker KYC and activation, higher marketing cost).

**Relationships:** `raw_data[Month]` → `Calendar[Date]` and `raw_data[Product]` → `dim_product[Product]` (many-to-one).

---

## 📐 DAX Measures

### Base pattern
```dax
Val = SUM(raw_data[Value])

GMV = CALCULATE([Val], raw_data[Metric] = "gmv")
Gross Revenue = CALCULATE([Val], raw_data[Metric] = "gross_revenue")
Processing Cost = CALCULATE([Val], raw_data[Metric] = "processing_cost")
Cashback = CALCULATE([Val], raw_data[Metric] = "cashback_cost")

Contribution Margin = [Gross Revenue] - [Processing Cost] - [Cashback]
CM % = DIVIDE([Contribution Margin], [Gross Revenue])
Take Rate = DIVIDE([Gross Revenue], [GMV])
```

### Users: stock, not flow
MAU is a stock metric, so for a year it shows the **last month** of the period instead of a sum:
```dax
MAU =
VAR lastM = CALCULATE(MAX(raw_data[Month]), raw_data[Metric] = "mau", REMOVEFILTERS(dim_product))
RETURN CALCULATE([MAU Sum], 'Calendar'[MonthStart] = lastM)

Churn Rate = AVERAGEX(VALUES('Calendar'[MonthStart]), DIVIDE([Churned Users], [MAU Prev Month]))
```

### Funnel and cohorts
```dax
Sign-ups = CALCULATE([Val], raw_data[Metric] = "signups", REMOVEFILTERS(dim_product))
KYC Rate = DIVIDE([KYC Verified], [Sign-ups])
Cohort Conv % = CALCULATE(AVERAGE(raw_data[Value]), raw_data[Metric] = "first_pay_cum_rate", REMOVEFILTERS(dim_product))

Funnel Value = SWITCH(SELECTEDVALUE('Funnel Step'[Order]), 1, [Sign-ups], 2, [KYC Verified], 3, [First Payers])
WF Value = SWITCH(SELECTEDVALUE('WF Step'[Order]), 1, [Gross Revenue], 2, -[Processing Cost], 3, -[Cashback])
```

### Operating P&L (company level only)
Costs that cannot be split by product return BLANK when a product is selected:
```dax
EBITDA =
IF(ISFILTERED(dim_product[Product]), BLANK(),
    [Contribution Margin] + [Interest Income] - [KYC Cost] - [Fraud Losses] - [Support & Infra] - [Marketing])

EBITDA Margin = DIVIDE([EBITDA], [Gross Revenue] + [Interest Income])
```

### YoY KPI cards
```dax
Gross Revenue PY = CALCULATE([Gross Revenue], DATEADD('Calendar'[Date], -12, MONTH))

KPI Gross Revenue Delta =
VAR c = [Gross Revenue]
VAR p = [Gross Revenue PY]
VAR d = DIVIDE(c, p) - 1
RETURN IF(ISBLANK(p), "no prior year",
    IF(d >= 0, UNICHAR(9650) & " +", UNICHAR(9660) & " ") & FORMAT(d, "0.0%") & "  YoY")

KPI Gross Revenue Colour =
VAR c = [Gross Revenue]
VAR p = [Gross Revenue PY]
RETURN IF(ISBLANK(p), "#8B91A0", IF(c >= p, "#2E9E6B", "#D04E5C"))
```

### P&L matrix: one measure for all rows
Each matrix row has a `Key` in `dim_pnl_lines`; one measure picks the right metric for it:
```dax
PL Line =
VAR lk = SELECTEDVALUE(dim_pnl_lines[Key])
VAR prod = SELECTEDVALUE(dim_pnl_lines[Product])
VAR age = SELECTEDVALUE(dim_pnl_lines[CohortAge])
VAR hasP = NOT ISBLANK(prod)
RETURN
SWITCH(lk,
    "signups", [Sign-ups],
    "kyc_rate", [KYC Rate],
    "cohort", CALCULATE([Cohort Conv %], raw_data[CohortAge] = age),
    "mau", [MAU],
    "users", CALCULATE([MAU], TREATAS({prod}, dim_product[Product])),
    "gmv", IF(hasP, CALCULATE([GMV], TREATAS({prod}, dim_product[Product])), [GMV]),
    "rev", IF(hasP, CALCULATE([Gross Revenue], TREATAS({prod}, dim_product[Product])), [Gross Revenue]),
    "proc", -[Processing Cost],
    "cb", -[Cashback],
    "cm", IF(hasP, CALCULATE([Contribution Margin], TREATAS({prod}, dim_product[Product])), [Contribution Margin]),
    "ebitda", [EBITDA],
    ...
)
```
`PL Value` formats the result by the row's format ($M / count / %), shows prior-year and YoY columns, and `PL Font` / `PL Back` colour the cells: green or red YoY depending on the `LowerIsBetter` flag, shaded section and total rows.

---

## 🛠️ Tech Stack

| Tool | Usage |
|---|---|
| Python (pandas, numpy) | Synthetic dataset with seasonality and business events |
| Power Query (M) | Loading the long-format fact table and dictionaries |
| DAX | Metric pattern, stock vs flow logic, cohorts, operating P&L, dynamic matrix formatting |
| Power BI Desktop | Report, custom theme, conditional formatting |
