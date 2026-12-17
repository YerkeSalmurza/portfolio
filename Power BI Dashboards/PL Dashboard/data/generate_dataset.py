"""Synthetic dataset for a 'Wallet Product P&L' dashboard.
Same long format idea as the old fintech P&L (month x metric x type x cohort age -> value),
but different product lines, metric set, scale (USD) and period (2025-01 .. 2026-12)."""
import sys, json, math
import numpy as np, pandas as pd

OUT_XLSX, OUT_JSON = sys.argv[1], sys.argv[2]
rng = np.random.default_rng(2026)
months = pd.date_range("2025-01-01", "2026-12-01", freq="MS")
N = len(months)
t = np.arange(N)
season = np.array([0.94, 0.95, 1.00, 1.01, 1.02, 1.00, 0.98, 0.99, 1.02, 1.04, 1.06, 1.12])[months.month - 1]
noise = lambda s=0.02: 1 + rng.normal(0, s, N)

PRODUCTS = {  # share of MAU using it, txn per user, avg ticket $, take rate, processing cost % of GMV, cashback % of GMV
    "Merchant QR":   dict(share=0.58, tpu=7.4, ticket=13.8,  take=0.0120, proc=0.0042, cb=0.0065, share_g=+0.0045),
    "Bill Pay":      dict(share=0.36, tpu=2.6, ticket=41.5,  take=0.0075, proc=0.0021, cb=0.0010, share_g=+0.0010),
    "Mobile Top-up": dict(share=0.44, tpu=3.1, ticket=6.2,   take=0.0260, proc=0.0110, cb=0.0020, share_g=-0.0020),  # card-funded top-ups: acquiring eats ~40% of the operator fee
    "Remittance":    dict(share=0.08, tpu=1.7, ticket=168.0, take=0.0185, proc=0.0098, cb=0.0000, share_g=+0.0012),  # payout partner + FX spread
}
# one-off business events (month index from 2025-01)
CAMPAIGN = 14   # 2026-03: paid acquisition campaign -> sign-up spike, weaker KYC/activation, double marketing spend
OUTAGE = 7      # 2025-08: processing outage -> fewer transactions, churn spike the month after
rows = []
def add(metric, vals, product=None, age=None, month_idx=None):
    for i, v in enumerate(vals):
        if v is None or (isinstance(v, float) and math.isnan(v)): continue
        rows.append((months[i if month_idx is None else month_idx], metric, product, age, float(v)))

# ---------- acquisition ----------
signups = 58000 * (1.018 ** t) * season * noise(0.06)
signups[CAMPAIGN] *= 1.38; signups[CAMPAIGN + 1] *= 1.12
signups = np.round(signups)
kyc_rate = np.clip(0.69 + 0.004 * t + rng.normal(0, 0.018, N), 0.6, 0.86)
kyc_rate[CAMPAIGN] -= 0.06
kyc = np.round(signups * kyc_rate)
add("signups", signups); add("kyc_verified", kyc)

# ---------- activation cohorts: cumulative first-payment rate by cohort age ----------
AGES = range(0, 7)
for c in range(N):
    ceiling = 0.47 + 0.0035 * c + rng.normal(0, 0.022) - (0.07 if c == CAMPAIGN else 0)
    speed = 1.45 + rng.normal(0, 0.18)
    for a in AGES:
        if c + a > N - 1: break
        rate = ceiling * (1 - math.exp(-(a + 1) / speed))
        rows.append((months[c], "first_pay_cum_rate", None, a, round(rate, 4)))
        rows.append((months[c], "first_payers_cum", None, a, round(kyc[c] * rate)))

# ---------- engagement ----------
mau = np.round(412000 * (1.026 ** t) * (season ** 0.6) * noise(0.012))
churn_rate = np.clip(0.155 - 0.0018 * t + rng.normal(0, 0.009, N), 0.09, 0.22)
churn_rate[OUTAGE + 1] += 0.025; churn_rate[CAMPAIGN + 2] += 0.015   # outage fallout; low-quality campaign users leave
churned = np.round(np.r_[mau[0], mau[:-1]] * churn_rate)
retained = np.round(np.r_[mau[0], mau[:-1]] - churned)
wb1 = np.clip(0.24 + 0.0020 * t + rng.normal(0, 0.008, N), 0, 1)
wb2 = np.clip(0.11 + 0.0012 * t + rng.normal(0, 0.006, N), 0, 1)
winback_m3 = np.round(churned * (0.05 + rng.normal(0, 0.004, N)))
winback = np.round(np.r_[churned[0], churned[:-1]] * wb1 + np.r_[churned[0], churned[0], churned[:-2]] * wb2 + winback_m3)
add("mau", mau); add("retained_users", retained); add("churned_users", churned)
add("winback_rate_m1", np.round(wb1, 4)); add("winback_rate_m2", np.round(wb2, 4))
add("winback_m3plus_users", winback_m3); add("winback_users", winback)

# ---------- product lines ----------
GMV_TOT = np.zeros(N)
for p, k in PRODUCTS.items():
    share = np.clip(k["share"] + k["share_g"] * t + rng.normal(0, 0.006, N), 0.03, 0.9)
    users = np.round(mau * share)
    tpu = k["tpu"] * (1 + 0.006 * t) * season * noise(0.03)
    tpu[OUTAGE] *= 0.91
    txn = np.round(users * tpu)
    ticket = k["ticket"] * (1 + 0.003 * t) * noise(0.025)
    gmv = np.round(txn * ticket, 2)
    GMV_TOT += gmv
    take = k["take"] * noise(0.03)
    rev = np.round(gmv * take, 2)
    proc = np.round(gmv * k["proc"] * noise(0.03), 2)
    cbr = k["cb"] * (1.6 - 0.035 * t if p == "Merchant QR" else 1.0)   # QR cashback launch campaign fades out
    cb = np.round(gmv * np.clip(cbr, 0, None) * noise(0.05), 2)
    add("active_users", users, p); add("txn_count", txn, p); add("gmv", gmv, p)
    add("gross_revenue", rev, p); add("processing_cost", proc, p); add("cashback_cost", cb, p)

# ---------- company-level P&L below contribution margin ----------
balance = 19.0 * (1.012 ** t) * noise(0.03)                       # avg customer balance per MAU, USD
add("float_interest_income", np.round(mau * balance * 0.062 / 12, 2))  # interest earned on customer balances
add("kyc_cost", np.round(signups * 0.93 * 0.85 * noise(0.03), 2))     # ~0.93 checks per sign-up x $0.85 per check
fraud = GMV_TOT * 0.00028 * noise(0.15); fraud[OUTAGE] *= 1.6
add("fraud_losses", np.round(fraud, 2))                             # fraud write-offs and lost chargebacks
add("support_infra_cost", np.round(mau * 0.105 * noise(0.04), 2))   # support, cloud, SMS per active user
mkt = signups * 3.4 * noise(0.08); mkt[CAMPAIGN] *= 1.9; mkt[CAMPAIGN - 1] *= 1.3
add("marketing_cost", np.round(mkt, 2))                            # paid acquisition + brand

raw = pd.DataFrame(rows, columns=["Month", "Metric", "Product", "CohortAge", "Value"])
raw["CohortAge"] = raw["CohortAge"].astype("Int64")

# ---------- P&L line dictionary (matrix rows) ----------
P = list(PRODUCTS)
NB, ZW = "\u00a0", "\u200b"
lines = []
def SEC(section): pass   # blocks are the first level of the matrix rows (Section column), no separate header rows
def L(section, line, key, product=None, age=None, fmt="#,0", low=0, tot=0):
    lines.append(dict(Section=section, Line=line, Product=product, CohortAge=age, Format=fmt, Key=key, LowerIsBetter=low, IsTotal=tot))
S = "1. ACQUISITION"; SEC(S); L(S, "Sign-ups", "signups"); L(S, "KYC verified", "kyc"); L(S, "KYC pass rate", "kyc_rate", fmt="0.0%")
S = "2. ACTIVATION (FIRST PAYMENT BY COHORT AGE)"; SEC(S)
for a in AGES: L(S, f"Cohort M{a}", "cohort", age=a, fmt="0.0%")
S = "3. ENGAGEMENT"; SEC(S); L(S, "Monthly active users", "mau")
for p in P: L(S, "Active users", "users", p)
L(S, "Transactions per active user", "tpu", fmt="0.00")
S = "4. RETENTION"; SEC(S); L(S, "Retained users", "retained"); L(S, "Churned users", "churned", low=1); L(S, "Churn rate", "churn_rate", fmt="0.0%", low=1)
L(S, "Win-back rate M1", "wb1", fmt="0.0%"); L(S, "Win-back rate M2", "wb2", fmt="0.0%"); L(S, "Win-back users M3+", "wb3"); L(S, "Win-back users", "winback")
S = "5. VOLUME"; SEC(S); L(S, "Transactions", "txn")
for p in P: L(S, "Transactions", "txn", p)
L(S, "GMV", "gmv", fmt="$M")
for p in P: L(S, "GMV", "gmv", p, fmt="$M")
L(S, "Average ticket, $", "ticket", fmt="#,0.00")
S = "6. UNIT ECONOMICS"; SEC(S); L(S, "Gross revenue", "rev", fmt="$M")
for p in P: L(S, "Gross revenue", "rev", p, fmt="$M")
L(S, "Take rate", "take", fmt="0.00%")
L(S, "Processing cost", "proc", fmt="$M", low=1); L(S, "Cashback & promo", "cb", fmt="$M", low=1)
L(S, "Contribution margin", "cm", fmt="$M", tot=1)
for p in P: L(S, "Contribution margin", "cm", p, fmt="$M")
L(S, "Contribution margin, %", "cmp", fmt="0.0%", tot=1)
S = "7. OPERATING P&L"; SEC(S); L(S, "Contribution margin", "cm", fmt="$M")
L(S, "Interest income on balances", "float", fmt="$M"); L(S, "KYC checks", "kyc_cost", fmt="$M", low=1)
L(S, "Fraud & chargebacks", "fraud", fmt="$M", low=1); L(S, "Support & infrastructure", "support", fmt="$M", low=1)
L(S, "Marketing & acquisition", "mkt", fmt="$M", low=1)
L(S, "EBITDA", "ebitda", fmt="$M", tot=1); L(S, "EBITDA margin, %", "ebitdap", fmt="0.0%", tot=1)
dim = pd.DataFrame(lines); dim.insert(0, "Order", range(1, len(dim) + 1))
dim["SectionOrder"] = dim["Section"].str[0].astype(int)
seen = {}
def label(r):
    base = r.Section.upper() if r.Key == "section" else ((NB * 6 + r.Product) if isinstance(r.Product, str) else r.Line)
    k = seen.get(base, 0); seen[base] = k + 1
    return base + ZW * k
dim["RowLabel"] = [label(r) for r in dim.itertuples()]
dim["CohortAge"] = dim["CohortAge"].astype("Int64")

dim_product = pd.DataFrame([(i + 1, p, k["take"], k["ticket"]) for i, (p, k) in enumerate(PRODUCTS.items())],
                           columns=["ProductOrder", "Product", "TargetTakeRate", "TypicalTicketUSD"])
dictionary = pd.DataFrame([
    ("signups", "New accounts created in the month"),
    ("kyc_verified", "Accounts that passed identity verification in the month (cohort base)"),
    ("first_pay_cum_rate", "Share of a KYC cohort that made its first payment by cohort age = CohortAge (cumulative)"),
    ("first_payers_cum", "Number of cohort users who made their first payment by cohort age (cumulative)"),
    ("mau", "Users with at least one successful payment in the month"),
    ("retained_users", "Last month's active users who were active again this month"),
    ("churned_users", "Last month's active users with no payment this month"),
    ("winback_rate_m1", "Share of users churned 1 month ago who came back this month"),
    ("winback_rate_m2", "Share of users churned 2 months ago who came back this month"),
    ("winback_m3plus_users", "Users churned 3+ months ago who came back this month"),
    ("winback_users", "All returning users this month"),
    ("active_users", "Users with at least one payment in the product (users can use several products)"),
    ("txn_count", "Successful transactions"),
    ("gmv", "Gross merchandise value, USD"),
    ("gross_revenue", "Fee and interchange revenue, USD"),
    ("processing_cost", "Acquirer / switch / SMS cost, USD"),
    ("cashback_cost", "Cashback and promo spend, USD"),
    ("float_interest_income", "Interest earned on customer balances, USD"),
    ("kyc_cost", "Identity verification vendor cost, USD"),
    ("fraud_losses", "Fraud write-offs and lost chargebacks, USD"),
    ("support_infra_cost", "Customer support, cloud and SMS cost, USD"),
    ("marketing_cost", "Paid acquisition and brand marketing, USD"),
], columns=["Metric", "Description"])

with pd.ExcelWriter(OUT_XLSX, engine="openpyxl") as w:
    out = raw.copy(); out["Month"] = out["Month"].dt.date
    out.to_excel(w, "raw_data", index=False)
    dim.to_excel(w, "dim_pnl_lines", index=False)
    dim_product.to_excel(w, "dim_product", index=False)
    dictionary.to_excel(w, "metric_dictionary", index=False)
print("rows", len(raw), "lines", len(dim))

# ---------- summary json for the mockup ----------
def series(metric, product=None):
    d = raw[(raw.Metric == metric) & (raw.CohortAge.isna())]
    d = d[d.Product == product] if product else d[d.Product.isna()]
    return d.set_index("Month")["Value"].reindex(months).tolist()
def sum_products(metric): return np.sum([series(metric, p) for p in P], axis=0).tolist()
coh = raw[raw.Metric == "first_pay_cum_rate"].pivot(index="Month", columns="CohortAge", values="Value").reindex(months)
J = dict(months=[m.strftime("%Y-%m") for m in months], products=P,
         signups=signups.tolist(), kyc=kyc.tolist(), mau=mau.tolist(), churned=churned.tolist(), retained=retained.tolist(),
         winback=winback.tolist(), wb1=wb1.tolist(),
         gmv={p: series("gmv", p) for p in P}, rev={p: series("gross_revenue", p) for p in P},
         proc={p: series("processing_cost", p) for p in P}, cb={p: series("cashback_cost", p) for p in P},
         txn={p: series("txn_count", p) for p in P}, users={p: series("active_users", p) for p in P},
         cohort=[[None if pd.isna(v) else v for v in row] for row in coh.values.tolist()])
json.dump(J, open(OUT_JSON, "w"))
print("ok")
