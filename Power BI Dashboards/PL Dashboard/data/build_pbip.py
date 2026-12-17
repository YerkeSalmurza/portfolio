"""Build 'Product PL Dashboard' PBIP from the Sales Performance project skeleton."""
import json, os, sys, shutil, uuid, copy
BASE, OUT, XLSX = sys.argv[1], sys.argv[2], sys.argv[3]
NAME = "Product PL Dashboard"
OLD = "Sales Performance Dashboard"
if os.path.exists(OUT): shutil.rmtree(OUT)
shutil.copytree(BASE, OUT)
os.rename(os.path.join(OUT, OLD + ".pbip"), os.path.join(OUT, NAME + ".pbip"))
for suf in (".Report", ".SemanticModel"): os.rename(os.path.join(OUT, OLD + suf), os.path.join(OUT, NAME + suf))
RP, SM = os.path.join(OUT, NAME + ".Report"), os.path.join(OUT, NAME + ".SemanticModel")
def rw(p, f):
    s = open(p, encoding="utf-8").read(); open(p, "w", encoding="utf-8", newline="").write(f(s))
rw(os.path.join(OUT, NAME + ".pbip"), lambda s: s.replace(OLD, NAME))
rw(os.path.join(RP, "definition.pbir"), lambda s: s.replace(OLD, NAME))
for d in (RP, SM):
    p = os.path.join(d, ".platform"); j = json.load(open(p, encoding="utf-8"))
    j["metadata"]["displayName"] = NAME; j["config"]["logicalId"] = str(uuid.uuid4())
    json.dump(j, open(p, "w", encoding="utf-8"), indent=2)
for p in ["diagramLayout.json", os.path.join("definition", "cultures")]:
    q = os.path.join(SM, p)
    if os.path.isdir(q): shutil.rmtree(q)
    elif os.path.exists(q): os.remove(q)
shutil.rmtree(os.path.join(SM, ".pbi"), ignore_errors=True)
shutil.rmtree(os.path.join(RP, ".pbi"), ignore_errors=True)

# ======================================================== MODEL
TD = os.path.join(SM, "definition", "tables"); shutil.rmtree(TD); os.makedirs(TD)
G = lambda: str(uuid.uuid4())
def col(name, dtype, src=None, fmt=None, hidden=False, sort=None, summ="none", expr=None, calc_tbl=False, extra=""):
    qn_ = (lambda n: f"'{n}'" if " " in n else n)
    s = f"\tcolumn {qn_(name)}" + (f" = {expr}" if expr else "") + "\n"
    if dtype: s += f"\t\tdataType: {dtype}\n"
    if hidden: s += "\t\tisHidden\n"
    if fmt: s += f"\t\tformatString: {fmt}\n"
    s += f"\t\tlineageTag: {G()}\n\t\tsummarizeBy: {summ}\n"
    if calc_tbl: s += "\t\tisNameInferred\n"
    if src: s += f"\t\tsourceColumn: {src}\n"
    if sort: s += f"\t\tsortByColumn: {qn_(sort)}\n"
    s += extra
    s += "\n\t\tannotation SummarizationSetBy = Automatic\n"
    if dtype == "dateTime": s += "\n\t\tannotation UnderlyingDateTimeDataType = Date\n"
    return s + "\n"
def mpart(tname, sheet, types):
    return (f"\tpartition {tname} = m\n\t\tmode: import\n\t\tsource =\n\t\t\t\tlet\n"
            f"\t\t\t\t    Source = Excel.Workbook(File.Contents(\"{XLSX}\"), null, true),\n"
            f"\t\t\t\t    Sheet = Source{{[Item=\"{sheet}\",Kind=\"Sheet\"]}}[Data],\n"
            f"\t\t\t\t    #\"Promoted Headers\" = Table.PromoteHeaders(Sheet, [PromoteAllScalars=true]),\n"
            f"\t\t\t\t    #\"Changed Type\" = Table.TransformColumnTypes(#\"Promoted Headers\",{{{types}}})\n"
            f"\t\t\t\tin\n\t\t\t\t    #\"Changed Type\"\n\n\tannotation PBI_ResultType = Table\n")
def write_table(name, body):
    qn = f"'{name}'" if (" " in name or "&" in name) else name
    open(os.path.join(TD, name + ".tmdl"), "w", encoding="utf-8", newline="").write(f"table {qn}\n\tlineageTag: {G()}\n\n" + body)

write_table("raw_data",
    col("Month", "dateTime", "Month", "Long Date") + col("Metric", "string", "Metric") + col("Product", "string", "Product") +
    col("CohortAge", "int64", "CohortAge", "0") + col("Value", "double", "Value", summ="sum") +
    col("CohortLabel", "string", expr='IF(ISBLANK(raw_data[CohortAge]), BLANK(), "M" & raw_data[CohortAge])', sort="CohortAge") +
    mpart("raw_data", "raw_data", '{"Month", type date}, {"Metric", type text}, {"Product", type text}, {"CohortAge", Int64.Type}, {"Value", type number}'))
write_table("dim_product",
    col("ProductOrder", "int64", "ProductOrder", "0", hidden=True) + col("Product", "string", "Product", sort="ProductOrder") +
    col("TargetTakeRate", "double", "TargetTakeRate", "0.00%") + col("TypicalTicketUSD", "double", "TypicalTicketUSD", "#,0.00") +
    mpart("dim_product", "dim_product", '{"ProductOrder", Int64.Type}, {"Product", type text}, {"TargetTakeRate", type number}, {"TypicalTicketUSD", type number}'))
write_table("dim_pnl_lines",
    col("Order", "int64", "Order", "0", hidden=True) + col("Section", "string", "Section", sort="SectionOrder") + col("Line", "string", "Line") +
    col("Product", "string", "Product") + col("CohortAge", "int64", "CohortAge", "0") + col("Format", "string", "Format") +
    col("Key", "string", "Key") + col("LowerIsBetter", "int64", "LowerIsBetter", "0") + col("IsTotal", "int64", "IsTotal", "0") +
    col("SectionOrder", "int64", "SectionOrder", "0", hidden=True) + col("RowLabel", "string", "RowLabel", sort="Order") +
    mpart("dim_pnl_lines", "dim_pnl_lines", '{"Order", Int64.Type}, {"Section", type text}, {"Line", type text}, {"Product", type text}, {"CohortAge", Int64.Type}, {"Format", type text}, {"Key", type text}, {"LowerIsBetter", Int64.Type}, {"IsTotal", Int64.Type}, {"SectionOrder", Int64.Type}, {"RowLabel", type text}'))

def calc_table(name, cols, dax, extra=""):
    body = "".join(col(n, t, f"[{n}]", f, hidden=h, sort=s, calc_tbl=True) for n, t, f, h, s in cols)
    body += f"\tpartition {name if ' ' not in name else repr(name).replace(chr(34), '')} = calculated\n\t\tmode: import\n\t\tsource = ```\n" + "".join(f"\t\t\t\t{l}\n" for l in dax.strip().split("\n")) + "\t\t\t\t```\n" + extra
    write_table(name, body)
calc_table("Calendar", [("Date", "dateTime", "Long Date", False, None), ("Year", "int64", "0", False, None), ("Month Number", "int64", "0", True, None),
                        ("Month", "string", None, False, "Month Number"), ("MonthStart", "dateTime", "Long Date", True, None),
                        ("YearMonthNum", "int64", "0", True, None), ("Month Year", "string", None, False, "YearMonthNum"), ("Year Month", "string", None, False, "YearMonthNum")],
    '''ADDCOLUMNS(
    CALENDAR(DATE(2025, 1, 1), DATE(2026, 12, 31)),
    "Year", YEAR([Date]),
    "Month Number", MONTH([Date]),
    "Month", FORMAT([Date], "mmm"),
    "MonthStart", DATE(YEAR([Date]), MONTH([Date]), 1),
    "YearMonthNum", YEAR([Date]) * 100 + MONTH([Date]),
    "Month Year", FORMAT([Date], "mmm yyyy"),
    "Year Month", FORMAT([Date], "yyyy-mm")
)''')
# mark as date table
p = os.path.join(TD, "Calendar.tmdl"); s = open(p, encoding="utf-8").read()
s = s.replace("table Calendar\n", "table Calendar\n\tdataCategory: Time\n", 1).replace("\tcolumn Date\n\t\tdataType: dateTime\n", "\tcolumn Date\n\t\tdataType: dateTime\n\t\tisKey\n", 1)
open(p, "w", encoding="utf-8", newline="").write(s)
calc_table("WF Step", [("Order", "int64", "0", True, None), ("Step", "string", None, False, "Order")],
    'DATATABLE("Order", INTEGER, "Step", STRING, {{1, "Gross revenue"}, {2, "Processing cost"}, {3, "Cashback & promo"}})')
calc_table("Funnel Step", [("Order", "int64", "0", True, None), ("Step", "string", None, False, "Order")],
    'DATATABLE("Order", INTEGER, "Step", STRING, {{1, "Sign-ups"}, {2, "KYC verified"}, {3, "Made first payment"}})')
_cols = [(k + 1, f"{y}-{m:02d}", y, y * 100 + m) for k, (y, m) in enumerate((y, m) for y in (2025, 2026) for m in range(1, 13))]
calc_table("PL Columns", [("Order", "int64", "0", True, None), ("Column", "string", None, False, "Order"), ("Year", "int64", "0", True, None), ("YearMonthNum", "int64", "0", True, None)],
    'DATATABLE("Order", INTEGER, "Column", STRING, "Year", INTEGER, "YearMonthNum", INTEGER, {' + ", ".join(f'{{{o}, "{l}", {y}, {ym}}}' for o, l, y, ym in _cols) + '})')

RD = lambda m: f'CALCULATE([Val], raw_data[Metric] = "{m}", REMOVEFILTERS(dim_product))'
RP_ = lambda m: f'CALCULATE([Val], raw_data[Metric] = "{m}")'
UP, DN = "UNICHAR(9650)", "UNICHAR(9660)"
MEAS = [
 ("Val", "SUM(raw_data[Value])", "#,0", "Base"),
 ("Sign-ups", RD("signups"), "#,0", "Acquisition"),
 ("KYC Verified", RD("kyc_verified"), "#,0", "Acquisition"),
 ("KYC Rate", "DIVIDE([KYC Verified], [Sign-ups])", "0.0%", "Acquisition"),
 ("Cohort Conv %", 'CALCULATE(AVERAGE(raw_data[Value]), raw_data[Metric] = "first_pay_cum_rate", REMOVEFILTERS(dim_product))', "0%", "Acquisition"),
 ("First Payers", "SUMX(VALUES('Calendar'[MonthStart]), CALCULATE(MAX(raw_data[Value]), raw_data[Metric] = \"first_payers_cum\", REMOVEFILTERS(dim_product)))", "#,0", "Acquisition"),
 ("MAU Sum", f'IF(ISFILTERED(dim_product[Product]), {RP_("active_users")}, {RD("mau")})', "#,0", "Engagement"),
 ("MAU", "VAR lastM = CALCULATE(MAX(raw_data[Month]), raw_data[Metric] = \"mau\", REMOVEFILTERS(dim_product))\nRETURN CALCULATE([MAU Sum], 'Calendar'[MonthStart] = lastM)", "#,0", "Engagement"),
 ("MAU Total", "CALCULATE([MAU], REMOVEFILTERS(dim_product))", "#,0", "Engagement"),
 ("Product Reach %", "DIVIDE([MAU], [MAU Total])", "0.0%", "Engagement"),
 ("Txn per User", "DIVIDE([Transactions], [MAU Sum])", "0.00", "Engagement"),
 ("Retained Users", "VAR lastM = CALCULATE(MAX(raw_data[Month]), raw_data[Metric] = \"retained_users\", REMOVEFILTERS(dim_product))\nRETURN CALCULATE(" + RD("retained_users") + ", 'Calendar'[MonthStart] = lastM)", "#,0", "Retention"),
 ("Churned Users", RD("churned_users"), "#,0", "Retention"),
 ("MAU Prev Month", "CALCULATE(" + RD("mau") + ", DATEADD('Calendar'[Date], -1, MONTH))", "#,0", "Retention"),
 ("Churn Rate", "AVERAGEX(VALUES('Calendar'[MonthStart]), DIVIDE([Churned Users], [MAU Prev Month]))", "0.0%", "Retention"),
 ("Win-back Rate M1", 'CALCULATE(AVERAGE(raw_data[Value]), raw_data[Metric] = "winback_rate_m1", REMOVEFILTERS(dim_product))', "0.0%", "Retention"),
 ("Win-back Rate M2", 'CALCULATE(AVERAGE(raw_data[Value]), raw_data[Metric] = "winback_rate_m2", REMOVEFILTERS(dim_product))', "0.0%", "Retention"),
 ("Win-back Users M3+", RD("winback_m3plus_users"), "#,0", "Retention"),
 ("Win-back Users", RD("winback_users"), "#,0", "Retention"),
 ("Transactions", RP_("txn_count"), "#,0", "Volume"),
 ("GMV", RP_("gmv"), "#,0", "Volume"),
 ("Average Ticket", "DIVIDE([GMV], [Transactions])", "#,0.00", "Volume"),
 ("Gross Revenue", RP_("gross_revenue"), "#,0", "P&L"),
 ("Processing Cost", RP_("processing_cost"), "#,0", "P&L"),
 ("Cashback", RP_("cashback_cost"), "#,0", "P&L"),
 ("Contribution Margin", "[Gross Revenue] - [Processing Cost] - [Cashback]", "#,0", "P&L"),
 ("CM %", "DIVIDE([Contribution Margin], [Gross Revenue])", "0.0%", "P&L"),
 ("Take Rate", "DIVIDE([Gross Revenue], [GMV])", "0.00%", "P&L"),
 ("Interest Income", "IF(ISFILTERED(dim_product[Product]), BLANK(), " + RD("float_interest_income") + ")", "#,0", "Operating P&L"),
 ("KYC Cost", "IF(ISFILTERED(dim_product[Product]), BLANK(), " + RD("kyc_cost") + ")", "#,0", "Operating P&L"),
 ("Fraud Losses", "IF(ISFILTERED(dim_product[Product]), BLANK(), " + RD("fraud_losses") + ")", "#,0", "Operating P&L"),
 ("Support & Infra", "IF(ISFILTERED(dim_product[Product]), BLANK(), " + RD("support_infra_cost") + ")", "#,0", "Operating P&L"),
 ("Marketing", "IF(ISFILTERED(dim_product[Product]), BLANK(), " + RD("marketing_cost") + ")", "#,0", "Operating P&L"),
 ("EBITDA", "IF(ISFILTERED(dim_product[Product]), BLANK(), [Contribution Margin] + [Interest Income] - [KYC Cost] - [Fraud Losses] - [Support & Infra] - [Marketing])", "#,0", "Operating P&L"),
 ("EBITDA Margin", "DIVIDE([EBITDA], [Gross Revenue] + [Interest Income])", "0.0%", "Operating P&L"),
]
for m, f in [("MAU", "#,0"), ("GMV", "#,0"), ("Gross Revenue", "#,0"), ("Contribution Margin", "#,0"), ("CM %", "0.0%")]:
    MEAS.append((f"{m} PY", f"CALCULATE([{m}], DATEADD('Calendar'[Date], -12, MONTH))", f, "Prior year"))
def kpi_delta(m, pp=False):
    if pp:
        body = f"VAR c = [{m}]\nVAR p = [{m} PY]\nVAR d = (c - p) * 100\nRETURN IF(ISBLANK(p), \"no prior year\", IF(d >= 0, {UP} & \" +\", {DN} & \" \") & FORMAT(d, \"0.0\", \"ru-RU\") & \" pp YoY\")"
    else:
        body = f"VAR c = [{m}]\nVAR p = [{m} PY]\nVAR d = DIVIDE(c, p) - 1\nRETURN IF(ISBLANK(p), \"no prior year\", IF(d >= 0, {UP} & \" +\", {DN} & \" \") & FORMAT(d, \"0.0%\", \"ru-RU\") & \"  YoY\")"
    col_ = f"VAR c = [{m}]\nVAR p = [{m} PY]\nRETURN IF(ISBLANK(p), \"#8B91A0\", IF(c >= p, \"#2E9E6B\", \"#D04E5C\"))"
    return [(f"KPI {m} Delta", body, None, "KPI"), (f"KPI {m} Colour", col_, None, "KPI")]
for m in ["MAU", "GMV", "Gross Revenue", "Contribution Margin"]: MEAS += kpi_delta(m)
MEAS += kpi_delta("CM %", True)
MEAS += [
 ("WF Value", "SWITCH(SELECTEDVALUE('WF Step'[Order]), 1, [Gross Revenue], 2, -[Processing Cost], 3, -[Cashback])", "#,0", "Visual"),
 ("Funnel Value", "SWITCH(SELECTEDVALUE('Funnel Step'[Order]), 1, [Sign-ups], 2, [KYC Verified], 3, [First Payers])", "#,0", "Visual"),
 ("Cohort Bg", 'VAR v = [Cohort Conv %]\nRETURN SWITCH(TRUE(), ISBLANK(v), "#FFFFFF", v < 0.30, "#EEEDF8", v < 0.38, "#D3D0EE", v < 0.44, "#B3AEE0", v < 0.48, "#8F88CC", v < 0.51, "#6A61B3", "#3D348B")', None, "Visual"),
 ("Cohort Font", 'IF([Cohort Conv %] >= 0.48, "#FFFFFF", "#1F2430")', None, "Visual"),
 ("Subtitle", '"FY " & SELECTEDVALUE(\'Calendar\'[Year], "all years") & " vs prior year  ·  USD"', None, "Visual"),
]
PL_LINE = r'''VAR lk = SELECTEDVALUE(dim_pnl_lines[Key])
VAR prod = SELECTEDVALUE(dim_pnl_lines[Product])
VAR age = SELECTEDVALUE(dim_pnl_lines[CohortAge])
VAR hasP = NOT ISBLANK(prod)
RETURN
SWITCH(lk,
    "signups", [Sign-ups],
    "kyc", [KYC Verified],
    "kyc_rate", [KYC Rate],
    "cohort", CALCULATE([Cohort Conv %], raw_data[CohortAge] = age),
    "mau", [MAU],
    "users", CALCULATE([MAU], TREATAS({prod}, dim_product[Product])),
    "tpu", [Txn per User],
    "retained", [Retained Users],
    "churned", [Churned Users],
    "churn_rate", [Churn Rate],
    "wb1", [Win-back Rate M1],
    "wb2", [Win-back Rate M2],
    "wb3", [Win-back Users M3+],
    "winback", [Win-back Users],
    "txn", IF(hasP, CALCULATE([Transactions], TREATAS({prod}, dim_product[Product])), [Transactions]),
    "gmv", IF(hasP, CALCULATE([GMV], TREATAS({prod}, dim_product[Product])), [GMV]),
    "ticket", [Average Ticket],
    "rev", IF(hasP, CALCULATE([Gross Revenue], TREATAS({prod}, dim_product[Product])), [Gross Revenue]),
    "take", [Take Rate],
    "proc", -[Processing Cost],
    "cb", -[Cashback],
    "cm", IF(hasP, CALCULATE([Contribution Margin], TREATAS({prod}, dim_product[Product])), [Contribution Margin]),
    "cmp", [CM %],
    "float", [Interest Income],
    "kyc_cost", -[KYC Cost],
    "fraud", -[Fraud Losses],
    "support", -[Support & Infra],
    "mkt", -[Marketing],
    "ebitda", [EBITDA],
    "ebitdap", [EBITDA Margin]
)'''
PL_CUR = "VAR c = SELECTEDVALUE('PL Columns'[Order])\nVAR ym = SELECTEDVALUE('PL Columns'[YearMonthNum])\nRETURN IF(c <= 24, CALCULATE([PL Line], KEEPFILTERS('Calendar'[YearMonthNum] = ym)), [PL Line])"
PL_PY = "CALCULATE([PL Line], DATEADD('Calendar'[Date], -12, MONTH))"
PL_D = r'''VAR fmt = SELECTEDVALUE(dim_pnl_lines[Format])
VAR cur = [PL Line]
VAR py = [PL PY]
VAR isPct = CONTAINSSTRING(fmt, "%")
RETURN IF(ISBLANK(cur) || ISBLANK(py), BLANK(), IF(isPct, (cur - py) * 100, DIVIDE(cur, py) - 1))'''
PL_VALUE = r'''VAR lk = SELECTEDVALUE(dim_pnl_lines[Key])
VAR fmt = SELECTEDVALUE(dim_pnl_lines[Format])
VAR c = SELECTEDVALUE('PL Columns'[Order])
VAR zw = UNICHAR(8203)
VAR v = IF(c = 26, [PL PY], [PL Cur])
VAR inYr = c > 24 || SELECTEDVALUE('PL Columns'[Year]) IN VALUES('Calendar'[Year])
VAR money =
    IF(ABS(v) >= 1e9, FORMAT(v / 1e9, "$#,0.00", "ru-RU") & "B",
    IF(ABS(v) >= 1e6, FORMAT(v / 1e6, "$#,0.00", "ru-RU") & "M",
        FORMAT(v / 1e3, "$#,0", "ru-RU") & "K"))
VAR big = IF(ABS(v) >= 1e7, FORMAT(v / 1e6, "#,0.0", "ru-RU") & "M", FORMAT(v, fmt, "ru-RU"))
VAR txt = IF(ISBLANK(v), BLANK(), IF(fmt = "$M", money, IF(fmt = "#,0", big, FORMAT(v, fmt, "ru-RU"))))
VAR cur = [PL Line]
VAR py = [PL PY]
VAR d = [PL Delta]
VAR isPct = CONTAINSSTRING(fmt, "%")
VAR yoy =
    SWITCH(TRUE(),
        ISBLANK(d), BLANK(),
        NOT isPct && py < 0 && cur > 0, UNICHAR(9650) & " turned +",
        isPct, IF(d >= 0, UNICHAR(9650) & " +", UNICHAR(9660) & " ") & FORMAT(d, "0.0", "ru-RU") & " pp",
        IF(d >= 0, UNICHAR(9650) & " +", UNICHAR(9660) & " ") & FORMAT(d, "0%", "ru-RU"))
VAR blockRow = ISINSCOPE(dim_pnl_lines[Section]) && NOT ISINSCOPE(dim_pnl_lines[RowLabel])
RETURN
SWITCH(TRUE(),
    blockRow, IF(inYr, zw),
    ISBLANK(lk), BLANK(),
    lk = "section", IF(inYr, zw),
    c = 27, yoy,
    txt)'''
PL_FONT = r'''VAR lk = SELECTEDVALUE(dim_pnl_lines[Key])
VAR low = SELECTEDVALUE(dim_pnl_lines[LowerIsBetter])
VAR c = SELECTEDVALUE('PL Columns'[Order])
VAR d = [PL Delta]
VAR v = [PL Cur]
RETURN SWITCH(TRUE(),
    c = 27 && NOT ISBLANK(d), IF((low = 1 && d <= 0) || (low <> 1 && d >= 0), "#2E9E6B", "#D04E5C"),
    c = 26, "#8B91A0",
    low <> 1 && v < 0, "#D04E5C",
    "#1F2430")'''
PL_BACK = r'''VAR lk = SELECTEDVALUE(dim_pnl_lines[Key])
VAR tot = SELECTEDVALUE(dim_pnl_lines[IsTotal])
VAR c = SELECTEDVALUE('PL Columns'[Order])
RETURN SWITCH(TRUE(),
    ISINSCOPE(dim_pnl_lines[Section]) && NOT ISINSCOPE(dim_pnl_lines[RowLabel]), "#E3E1F3",
    lk = "section", "#E9EBF0",
    tot = 1, "#E4F4F2",
    c IN {25, 26}, "#F7F8FA",
    "#FFFFFF")'''
MEAS += [("PL Line", PL_LINE, None, "P&L statement"), ("PL Cur", PL_CUR, None, "P&L statement"), ("PL PY", PL_PY, None, "P&L statement"),
         ("PL Delta", PL_D, None, "P&L statement"), ("PL Value", PL_VALUE, None, "P&L statement"),
         ("PL Font", PL_FONT, None, "P&L statement"), ("PL Back", PL_BACK, None, "P&L statement")]
body = ""
for n, e, f, folder in MEAS:
    ls = e.split("\n")
    body += f"\tmeasure '{n}' = " + (ls[0] + "\n" if len(ls) == 1 else "```\n" + "".join(f"\t\t\t{l}\n" for l in ls) + "\t\t\t```\n")
    if f: body += f"\t\tformatString: {f}\n"
    body += f"\t\tdisplayFolder: {folder}\n\t\tlineageTag: {G()}\n\n"
body += ("\tpartition _Measures = m\n\t\tmode: import\n\t\tsource =\n\t\t\t\tlet\n"
         "\t\t\t\t    Source = #table(type table [Dummy = number], {})\n\t\t\t\tin\n\t\t\t\t    Source\n\n\tannotation PBI_ResultType = Table\n")
body = body.replace("\tcolumn", "\tcolumn")
open(os.path.join(TD, "_Measures.tmdl"), "w", encoding="utf-8", newline="").write(f"table _Measures\n\tlineageTag: {G()}\n\n" +
    f"\tcolumn Dummy\n\t\tdataType: double\n\t\tisHidden\n\t\tlineageTag: {G()}\n\t\tsummarizeBy: none\n\t\tsourceColumn: Dummy\n\n" + body)

TABLES = ["raw_data", "dim_product", "dim_pnl_lines", "Calendar", "'WF Step'", "'Funnel Step'", "'PL Columns'", "_Measures"]
open(os.path.join(SM, "definition", "model.tmdl"), "w", encoding="utf-8", newline="").write(
    "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: ru-RU\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
    "annotation __PBI_TimeIntelligenceEnabled = 0\n\nannotation PBI_ProTooling = [\"DevMode\"]\n\n" + "".join(f"ref table {t}\n" for t in TABLES))
open(os.path.join(SM, "definition", "relationships.tmdl"), "w", encoding="utf-8", newline="").write(
    f"relationship {G()}\n\tfromColumn: raw_data.Month\n\ttoColumn: Calendar.Date\n\n"
    f"relationship {G()}\n\tfromColumn: raw_data.Product\n\ttoColumn: dim_product.Product\n")

# ======================================================== REPORT
PG = os.path.join(RP, "definition", "pages")
src_pg = os.path.join(PG, "190d295005da7db7be85")
def L(p): return json.load(open(p, encoding="utf-8"))
SRC = {v: L(os.path.join(src_pg, "visuals", v, "visual.json")) for v in os.listdir(os.path.join(src_pg, "visuals"))}
page_objects = L(os.path.join(src_pg, "page.json"))["objects"]
shutil.rmtree(PG); os.makedirs(PG)
SCH = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.15.0/schema.json"
lit = lambda v: {"expr": {"Literal": {"Value": v}}}
colr = lambda c: {"solid": {"color": lit(f"'{c}'")}}
MSR = lambda n: {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": n}}
COL = lambda t, c: {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}
mfill = lambda n: {"solid": {"color": {"expr": MSR(n)}}}
def proj(field, name=None):
    if "Measure" in field: q = "_Measures." + field["Measure"]["Property"]
    else: q = field["Column"]["Expression"]["SourceRef"]["Entity"] + "." + field["Column"]["Property"]
    d = {"field": field, "queryRef": q, "nativeQueryRef": name or q.split(".", 1)[1]}
    if name: d["displayName"] = name
    return d
off = lambda: [{"properties": {"show": lit("false")}}]
INK, INK2, INK3, SLATE, GOLD, GOOD, BAD = "#1F2430", "#5D6475", "#8B91A0", "#3D348B", "#1FA2A0", "#2E9E6B", "#D04E5C"
PCOL = {"Merchant QR": "#3D348B", "Bill Pay": "#1FA2A0", "Mobile Top-up": "#E07A5F", "Remittance": "#B9B4E8"}
def frame(title=None, sub=None):
    vco = {"background": [{"properties": {"show": lit("true"), "color": colr("#FFFFFF"), "transparency": lit("0D")}}],
           "border": [{"properties": {"show": lit("true"), "color": colr(GOLD), "radius": lit("10D"), "width": lit("1D")}}],
           "dropShadow": off(), "visualHeader": off(),
           "padding": [{"properties": {k: lit(v) for k, v in (("top", "10D"), ("bottom", "8D"), ("left", "12D"), ("right", "12D"))}}]}
    if title:
        vco["title"] = [{"properties": {"show": lit("true"), "text": lit(f"'{title}'"), "fontColor": colr(INK), "bold": lit("true"), "fontSize": lit("13D"), "alignment": lit("'left'")}}]
        if sub: vco["subTitle"] = [{"properties": {"show": lit("true"), "text": lit(f"'{sub}'"), "fontColor": colr(INK3), "fontSize": lit("10D"), "alignment": lit("'left'")}}]
    else:
        vco["title"] = off()
    return vco
Z = [1000]
def save(page, name, vtype, x, y, w, h, query=None, objects=None, vco=None, extra=None):
    Z[0] += 100
    v = {"visualType": vtype}
    if query: v["query"] = query
    v["objects"] = objects or {}
    v["visualContainerObjects"] = vco or {}
    v["drillFilterOtherVisuals"] = True
    if extra: v.update(extra)
    j = {"$schema": SCH, "name": name, "position": {"x": x, "y": y, "z": Z[0], "width": w, "height": h, "tabOrder": Z[0]}, "visual": v}
    d = os.path.join(PG, page, "visuals", name); os.makedirs(d, exist_ok=True)
    json.dump(j, open(os.path.join(d, "visual.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
def clone(page, src, name, **pos):
    j = copy.deepcopy(SRC[src]); j["name"] = name; j["position"].update(pos)
    d = os.path.join(PG, page, "visuals", name); os.makedirs(d, exist_ok=True)
    json.dump(j, open(os.path.join(d, "visual.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2); return j, os.path.join(d, "visual.json")
def dump(j, p): json.dump(j, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

P1, P2 = "pl01overview000000", "pl02statement00000"
def page(pid, disp, h):
    os.makedirs(os.path.join(PG, pid), exist_ok=True)
    dump({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json",
          "name": pid, "displayName": disp, "displayOption": "FitToWidth" if h > 900 else "FitToPage", "height": h, "width": 1400, "objects": copy.deepcopy(page_objects)},
         os.path.join(PG, pid, "page.json"))
page(P1, "Overview", 900); page(P2, "P&L statement", 1360)
dump({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
      "pageOrder": [P1, P2], "activePageName": P1}, os.path.join(PG, "pages.json"))

SLICERS = [("Year", "Calendar", "Year"), ("Month", "Calendar", "Month"), ("Product", "dim_product", "Product")]
def header(pg, pref, sub, nav, slicers=None, x0=828):
    clone(pg, "755a9f0211d85d8d6400", pref + "band", x=0, y=0, width=1400, height=100)
    clone(pg, "a7dashicon000000001", pref + "icon", x=20, y=23, width=54, height=54)
    j, p = clone(pg, "a5dashtitle00000001", pref + "title", x=82, y=14, width=560, height=74)
    j["visual"]["objects"]["general"][0]["properties"]["paragraphs"] = [
        {"textRuns": [{"value": "Product P&L Dashboard", "textStyle": {"fontWeight": "bold", "fontSize": "26pt", "color": "#ffffff"}}]},
        {"textRuns": [{"value": sub, "textStyle": {"fontSize": "10pt", "color": "#C8C5F0"}}]}]
    dump(j, p)
    for i, (lab, t, c) in enumerate(slicers or SLICERS):
        j, p = clone(pg, "50bc430b206bc0a1d028", pref + "slc" + lab.lower(), x=x0 + i * 188, y=14, width=176, height=72)
        j["visual"]["query"]["queryState"]["Values"]["projections"] = [dict(proj(COL(t, c), lab), active=True)]
        j["visual"]["query"].pop("sortDefinition", None)
        j["visual"]["syncGroup"] = {"groupName": lab, "fieldChanges": True, "filterChanges": True}
        if lab == "Year":
            j["visual"]["objects"]["general"][0]["properties"]["filter"] = ({"filter": {"Version": 2, "From": [{"Name": "c", "Entity": "Calendar", "Type": 0}],
                "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": "Year"}}], "Values": [[{"Literal": {"Value": "2026L"}}]]}}}]}})
            j["visual"]["objects"]["selection"] = [{"properties": {"singleSelect": lit("true"), "strictSingleSelect": lit("true")}}]
        dump(j, p)
    j, p = clone(pg, "a2tableviewbtn00001", pref + "nav", **nav[0])
    [e for e in j["visual"]["objects"]["text"] if "text" in e["properties"]][0]["properties"]["text"] = lit(f"'{nav[1]}'")
    j["visual"]["visualContainerObjects"]["visualLink"][0]["properties"]["navigationSection"] = lit(f"'{nav[2]}'")
    dump(j, p)

# ---------------- page 1
header(P1, "h1", "Digital wallet  ·  monthly product economics  ·  USD", (dict(x=1016, y=33, width=170, height=36), "▦  P&L statement", P2), slicers=SLICERS[:1], x0=1204)
KPIS = [("MAU", "Monthly active users"), ("GMV", "GMV"), ("Gross Revenue", "Gross revenue"), ("Contribution Margin", "Contribution margin"), ("CM %", "Contribution margin, %")]
KW = (1360 - 4 * 14) / 5
for i, (m, lab) in enumerate(KPIS):
    x = 20 + i * (KW + 14); q = "_Measures." + m; rid = "field-" + str(uuid.uuid4())
    disp = "1000000D" if m in ("GMV", "Gross Revenue", "Contribution Margin") else ("1000D" if m == "MAU" else "0D")
    objects = {
        "value": [{"properties": {"fontSize": lit("24D"), "bold": lit("true"), "fontColor": colr(INK), "labelDisplayUnits": lit(disp), "labelPrecision": lit("2L" if disp == "1000000D" else "1L")}, "selector": {"id": "default"}}],
        "label": [{"properties": {"fontColor": colr(INK2), "fontSize": lit("11D"), "bold": lit("true"), "heading": lit("'Normal'")}, "selector": {"id": "default"}}],
        "layout": [{"properties": {"style": lit("'Cards'"), "orientation": lit("1D"), "autoGrid": lit("true"), "rowCount": lit("1L"), "cellPadding": lit("0L")}},
                   {"properties": {"backgroundShow": lit("false")}, "selector": {"id": "default"}}],
        "referenceLabel": [{"properties": {"value": {"expr": MSR(f"KPI {m} Delta")}}, "selector": {"data": [{"dataViewWildcard": {"matchingOption": 0}}], "metadata": q, "id": rid, "order": 0}},
                           {"properties": {"backgroundShow": lit("false")}, "selector": {"id": "default"}}],
        "referenceLabelTitle": [{"properties": {"show": lit("false")}, "selector": {"metadata": q, "id": rid}}],
        "referenceLabelValue": [{"properties": {"valueFontSize": lit("11D"), "valueFontColor": mfill(f"KPI {m} Colour")}, "selector": {"data": [{"dataViewWildcard": {"matchingOption": 0}}], "metadata": q, "id": rid}}],
        "divider": [{"properties": {"show": lit("false")}, "selector": {"metadata": q}}],
        "outline": [{"properties": {"show": lit("false")}, "selector": {"id": "default"}}],
        "accentBar": [{"properties": {"show": lit("false")}, "selector": {"id": "default"}}],
        "fillCustom": [{"properties": {"show": lit("false")}}],
    }
    save(P1, f"k{i}card", "cardVisual", x, 114, KW, 118,
         {"queryState": {"Data": {"projections": [proj(MSR(m), lab)]}}}, objects, frame())

# waterfall
save(P1, "c1waterfall", "waterfallChart", 20, 246, 470, 290,
     {"queryState": {"Category": {"projections": [dict(proj(COL("WF Step", "Step"), "Step"), active=True)]}, "Y": {"projections": [proj(MSR("WF Value"), "Amount")]}},
      "sortDefinition": {"sort": [{"field": COL("WF Step", "Step"), "direction": "Ascending"}]}},
     {"sentimentColors": [{"properties": {"increaseFill": colr(SLATE), "decreaseFill": colr(BAD), "totalFill": colr(GOLD)}}],
      "labels": [{"properties": {"show": lit("true"), "labelDisplayUnits": lit("1000000D"), "labelPrecision": lit("2L"), "fontSize": lit("11D"), "color": colr(INK)}}],
      "valueAxis": [{"properties": {"show": lit("false"), "gridlineShow": lit("false"), "showAxisTitle": lit("false")}}],
      "categoryAxis": [{"properties": {"fontSize": lit("10D"), "showAxisTitle": lit("false"), "labelColor": colr(INK2)}}],
      "legend": off()},
     frame("From revenue to contribution margin", "Gross revenue minus costs; the last bar (Total) is the contribution margin"))
# CM % by product
save(P1, "c2cmbyproduct", "clusteredBarChart", 504, 246, 440, 290,
     {"queryState": {"Category": {"projections": [dict(proj(COL("dim_product", "Product")), active=True)]},
                     "Y": {"projections": [proj(MSR("CM % PY"), "Prior year"), proj(MSR("CM %"), "Selected year")]}},
      "sortDefinition": {"sort": [{"field": COL("dim_product", "Product"), "direction": "Ascending"}]}},
     {"dataPoint": [{"properties": {"fill": colr("#C9CDD6")}, "selector": {"metadata": "_Measures.CM % PY"}},
                    {"properties": {"fill": colr(SLATE)}, "selector": {"metadata": "_Measures.CM %"}}],
      "labels": [{"properties": {"show": lit("true"), "labelPrecision": lit("0L"), "fontSize": lit("10D"), "color": colr(INK)}}],
      "valueAxis": [{"properties": {"show": lit("false"), "gridlineShow": lit("false")}}],
      "categoryAxis": [{"properties": {"fontSize": lit("11D"), "showAxisTitle": lit("false"), "labelColor": colr(INK)}}],
      "legend": [{"properties": {"show": lit("true"), "position": lit("'Top'"), "fontSize": lit("10D"), "showTitle": lit("false")}}]},
     frame("Contribution margin % by product", "Prior year vs selected year"))
# funnel
save(P1, "c3funnel", "funnel", 958, 246, 422, 290,
     {"queryState": {"Category": {"projections": [dict(proj(COL("Funnel Step", "Step"), "Step"), active=True)]}, "Y": {"projections": [proj(MSR("Funnel Value"), "Users")]}},
      "sortDefinition": {"sort": [{"field": COL("Funnel Step", "Step"), "direction": "Ascending"}]}},
     {"dataPoint": [{"properties": {"fill": colr(SLATE)}}],
      "labels": [{"properties": {"show": lit("true"), "labelDisplayUnits": lit("1000D"), "labelPrecision": lit("0L"), "fontSize": lit("11D"), "color": colr("#FFFFFF")}}],
      "percentBarLabel": [{"properties": {"show": lit("true"), "fontSize": lit("10D"), "color": colr(INK2)}}],
      "categoryAxis": [{"properties": {"fontSize": lit("11D"), "color": colr(INK)}}]},
     frame("Acquisition funnel", "Cohorts of the selected period; first payment counted up to today"))
# revenue by product stacked
save(P1, "c4revbyproduct", "columnChart", 20, 550, 500, 330,
     {"queryState": {"Category": {"projections": [dict(proj(COL("Calendar", "Year")), active=True), dict(proj(COL("Calendar", "Month")), active=True)]},
                     "Series": {"projections": [proj(COL("dim_product", "Product"))]},
                     "Y": {"projections": [proj(MSR("Gross Revenue"), "Gross revenue")]}},
      "sortDefinition": {"sort": [{"field": COL("Calendar", "Year"), "direction": "Ascending"}]}},
     {"dataPoint": [{"properties": {"fill": colr(c)}, "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": COL("dim_product", "Product"), "Right": {"Literal": {"Value": f"'{p}'"}}}}}]}} for p, c in PCOL.items()],
      "valueAxis": [{"properties": {"labelDisplayUnits": lit("1000000D"), "fontSize": lit("10D"), "showAxisTitle": lit("false"), "gridlineColor": colr("#EEF0F3")}}],
      "categoryAxis": [{"properties": {"fontSize": lit("10D"), "showAxisTitle": lit("false"), "concatenateLabels": lit("false")}}],
      "legend": [{"properties": {"show": lit("true"), "position": lit("'Top'"), "fontSize": lit("10D"), "showTitle": lit("false")}}]},
     frame("Gross revenue by product", "Monthly, USD"))
# CM % line
save(P1, "c5cmline", "lineChart", 534, 550, 390, 330,
     {"queryState": {"Category": {"projections": [dict(proj(COL("Calendar", "Year")), active=True), dict(proj(COL("Calendar", "Month")), active=True)]},
                     "Y": {"projections": [proj(MSR("CM %"), "Selected year"), proj(MSR("CM % PY"), "Prior year")]}},
      "sortDefinition": {"sort": [{"field": COL("Calendar", "Year"), "direction": "Ascending"}]}},
     {"dataPoint": [{"properties": {"fill": colr(SLATE)}, "selector": {"metadata": "_Measures.CM %"}},
                    {"properties": {"fill": colr("#A9AFBC")}, "selector": {"metadata": "_Measures.CM % PY"}}],
      "lineStyles": [{"properties": {"strokeWidth": lit("2L")}}, {"properties": {"lineStyle": lit("'dashed'")}, "selector": {"metadata": "_Measures.CM % PY"}}],
      "valueAxis": [{"properties": {"fontSize": lit("10D"), "showAxisTitle": lit("false"), "gridlineColor": colr("#EEF0F3"), "start": lit("0.1D")}}],
      "categoryAxis": [{"properties": {"fontSize": lit("9D"), "showAxisTitle": lit("false"), "concatenateLabels": lit("false")}}],
      "legend": [{"properties": {"show": lit("true"), "position": lit("'Top'"), "fontSize": lit("10D"), "showTitle": lit("false")}}]},
     frame("Contribution margin, %", "By month, selected vs prior year"))
# cohort heatmap
CQ = "_Measures.Cohort Conv %"
save(P1, "c6cohort", "pivotTable", 938, 550, 442, 330,
     {"queryState": {"Rows": {"projections": [dict(proj(COL("Calendar", "Month Year"), "Cohort"), active=True)]},
                     "Columns": {"projections": [dict(proj(COL("raw_data", "CohortLabel"), "Age"), active=True)]},
                     "Values": {"projections": [proj(MSR("Cohort Conv %"), "Conversion")]}}},
     {"values": [{"properties": {"fontSize": lit("10D"), "backColorPrimary": colr("#FFFFFF"), "backColorSecondary": colr("#FFFFFF")}},
                 {"properties": {"backColor": mfill("Cohort Bg")}, "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": CQ}},
                 {"properties": {"fontColor": mfill("Cohort Font")}, "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": CQ}}],
      "columnHeaders": [{"properties": {"fontSize": lit("10D"), "bold": lit("true"), "fontColor": colr(INK2), "alignment": lit("'Center'")}}],
      "rowHeaders": [{"properties": {"fontSize": lit("10D"), "fontColor": colr(INK2), "showExpandCollapseButtons": lit("false")}}],
      "grid": [{"properties": {"gridVertical": lit("true"), "gridVerticalColor": colr("#FFFFFF"), "gridVerticalWeight": lit("2D"),
                               "gridHorizontal": lit("true"), "gridHorizontalColor": colr("#FFFFFF"), "gridHorizontalWeight": lit("2D"), "rowPadding": lit("2D")}}],
      "subTotals": [{"properties": {"rowSubtotals": lit("false"), "columnSubtotals": lit("false")}}],
      "columnWidth": [], "total": []},
     frame("First-payment conversion by KYC cohort", "Cumulative share of the cohort that paid by month M0…M6"))

# ---------------- page 2
header(P2, "h2", "P&L statement  ·  months of the selected year (yyyy-mm), full year and prior year", (dict(x=20, y=112, width=210, height=36), "◀  Back to overview", P1))
save(P2, "t1hint", "textbox", 246, 116, 700, 30, None,
     {"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": "FY = selected year  ·  Prior FY = year before  ·  YoY: % change, or pp for ratios  ·  green = better, red = worse", "textStyle": {"fontSize": "10pt", "color": "#5D6475"}}]}]}}]},
     {"background": off()})
PQ = "_Measures.PL Value"
save(P2, "t2plmatrix", "pivotTable", 20, 160, 1360, 1185,
     {"queryState": {"Rows": {"projections": [dict(proj(COL("dim_pnl_lines", "RowLabel"), "Line"), active=True)]},
                     "Columns": {"projections": [dict(proj(COL("PL Columns", "Column"), " "), active=True)]},
                     "Values": {"projections": [proj(MSR("PL Value"), "Value")]}},
      "sortDefinition": {"sort": [{"field": COL("dim_pnl_lines", "RowLabel"), "direction": "Ascending"}]}},
     {"values": [{"properties": {"fontSize": lit("10D"), "wordWrap": lit("false"), "backColorPrimary": colr("#FFFFFF"), "backColorSecondary": colr("#FFFFFF"), "fontColorPrimary": colr(INK), "fontColorSecondary": colr(INK)}},
                 {"properties": {"backColor": mfill("PL Back")}, "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": PQ}},
                 {"properties": {"fontColor": mfill("PL Font")}, "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": PQ}}],
      "columnFormatting": [{"properties": {"alignment": lit("'Right'")}, "selector": {"metadata": PQ}}],
      "columnHeaders": [{"properties": {"fontSize": lit("11D"), "bold": lit("true"), "fontColor": colr("#FFFFFF"), "alignment": lit("'Right'"), "backColor": colr(SLATE), "outline": lit("'None'"), "autoSizeColumnWidth": lit("false")}}],
      "columnWidth": [{"properties": {"value": lit("72D")}, "selector": {"metadata": PQ}}, {"properties": {"value": lit("236D")}, "selector": {"metadata": "dim_pnl_lines.RowLabel"}}],
      "rowHeaders": [{"properties": {"fontSize": lit("10D"), "fontColor": colr(INK), "showExpandCollapseButtons": lit("false"), "wordWrap": lit("false")}}],
      "grid": [{"properties": {"gridVertical": lit("false"), "gridHorizontal": lit("true"), "gridHorizontalColor": colr("#EEF0F3"), "rowPadding": lit("3D"), "outlineColor": colr("#C9CDD6")}}],
      "subTotals": [{"properties": {"rowSubtotals": lit("false"), "columnSubtotals": lit("false")}}]},
     frame("Product P&L statement", "USD  ·  users: last month of the period  ·  flows: sum  ·  ratios: period total ÷ period total"))
# ---------------- restyle: theme, icon, page background
RR = os.path.join(RP, "StaticResources", "RegisteredResources")
th = json.load(open(os.path.join(RR, "Slate_&_Gold7841156277073211.json"), encoding="utf-8"))
th["name"] = "Indigo & Teal"
th["dataColors"] = ["#3FC1B5", "#3D348B", "#1FA2A0", "#22204A", "#E07A5F", "#B9B4E8", "#DCDAF5", "#6A61B3", "#8F88CC", "#2E9E6B", "#D04E5C"] + th["dataColors"][11:]
th["background"], th["foreground"], th["tableAccent"] = "#F4F5FA", "#22204A", "#1FA2A0"
for fn in os.listdir(RR): os.remove(os.path.join(RR, fn))
THEME = "Indigo_&_Teal_PL.json"
json.dump(th, open(os.path.join(RR, THEME), "w", encoding="utf-8"), indent=2)
shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pl", "pl_icon.png"), os.path.join(RR, "pl_icon.png"))
rp = os.path.join(RP, "definition", "report.json"); rj = json.load(open(rp, encoding="utf-8"))
rj.pop("publicCustomVisuals", None)
rj["themeCollection"]["customTheme"]["name"] = THEME
for pk in rj["resourcePackages"]:
    if pk["name"] == "RegisteredResources":
        pk["items"] = [{"name": THEME, "path": THEME, "type": "CustomTheme"}, {"name": "pl_icon.png", "path": "pl_icon.png", "type": "Image"}]
json.dump(rj, open(rp, "w", encoding="utf-8"), indent=2)
for root, _, files in os.walk(PG):
    for fn in files:
        p = os.path.join(root, fn); s = open(p, encoding="utf-8").read()
        s2 = s.replace("spd_icon_gold.png", "pl_icon.png").replace("#383E4C", "#22204A").replace("#C9A54A", "#1FA2A0").replace("#C9A84C", "#1FA2A0")
        if fn == "page.json":
            j = json.loads(s2)
            j["objects"]["background"] = [{"properties": {"color": colr("#ECEEF5"), "transparency": lit("0D")}}]
            j["objects"]["outspace"] = [{"properties": {"color": colr("#D9DCE8"), "transparency": lit("0D")}}]
            s2 = json.dumps(j, ensure_ascii=False, indent=2)
        if s2 != s: open(p, "w", encoding="utf-8").write(s2)
print("built", OUT)
