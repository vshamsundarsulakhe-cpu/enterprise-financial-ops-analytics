"""Compute KPIs and render the three dashboard pages (PNG) from the CSVs in ../data.
Run: python scripts/analyze.py"""
import pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D, OUT = ROOT / "data", ROOT / "dashboard"
r = lambda n, **k: pd.read_csv(D / f"{n}.csv", **k)
sales = r("fact_sales", parse_dates=["OrderDate"]); orders = r("fact_orders", parse_dates=["OrderDate", "PromisedDate", "DeliveryDate"])
cust, prod = r("dim_customer"), r("dim_product")
inv, opex, capex, bud = r("fact_inventory", parse_dates=["MonthStart"]), r("fact_opex", parse_dates=["MonthStart"]), r("fact_capex", parse_dates=["MonthStart"]), r("fact_budget", parse_dates=["MonthStart"])

s = sales.merge(cust, on="CustomerID").merge(prod[["ProductID", "Category"]], on="ProductID")
s["Month"] = s.OrderDate.dt.to_period("M").dt.to_timestamp(); s["Year"] = s.OrderDate.dt.year
o = orders.merge(cust[["CustomerID", "Region"]], on="CustomerID")

BLUE, ORANGE, AQUA, YEL, GREY, INK = "#257de0", "#f47230", "#00b894", "#f2a600", "#c9c9c9", "#191919"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": GREY, "axes.grid": True, "grid.color": "#ececec", "axes.axisbelow": True,
                     "axes.titleweight": "bold", "axes.titlesize": 11, "axes.titlelocation": "left", "text.color": INK})
M = FuncFormatter(lambda v, _: f"${v/1e6:.1f}M")
M2 = FuncFormatter(lambda v, _: ("-" if v < 0 else "") + f"${abs(v)/1e6:.2f}M")

rev, gp, cogs = s.Revenue.sum(), s.GrossProfit.sum(), s.COGS.sum()
ox, cx = opex.OPEX.sum(), capex.CAPEX.sum()
oi = gp - ox
otd = o.DeliveredOnTime.mean(); otif = inv.SupplierOTIF.mean()
kpi = pd.Series({"Total Revenue": rev, "Gross Profit": gp, "Gross Margin %": gp / rev * 100, "OPEX": ox,
                 "Operating Income": oi, "Operating Margin %": oi / rev * 100, "CAPEX": cx,
                 "On-Time Delivery %": otd * 100, "Avg Stock-out Days": inv.StockOutDays.mean(), "Supplier OTIF %": otif * 100,
                 "Revenue vs Budget %": rev / bud.RevenueBudget.sum() * 100}).round(2)
kpi.rename("Value").to_csv(ROOT / "dashboard" / "kpi_summary.csv", header=True, index_label="KPI")
print(kpi.to_string())

def tiles(fig, items):
    for i, (v, l) in enumerate(items):
        ax = fig.add_axes([.03 + i * .16, .84, .145, .11]); ax.axis("off")
        ax.add_patch(plt.Rectangle((0, 0), 1, 1, fc="#f5f8fc", ec="#dbe6f5", transform=ax.transAxes))
        ax.text(.5, .58, v, ha="center", va="center", fontsize=19, weight="bold", color=BLUE)
        ax.text(.5, .18, l, ha="center", va="center", fontsize=9, color="#666")

# ---- Page 1: Executive summary ----
fig = plt.figure(figsize=(14, 8.5)); fig.suptitle("Enterprise Performance — Executive Summary", x=.03, ha="left", fontsize=17, weight="bold", y=.985)
tiles(fig, [(f"${rev/1e6:.1f}M", "Total Revenue"), (f"${gp/1e6:.1f}M", "Gross Profit"), (f"{gp/rev:.1%}", "Gross Margin"),
            (f"{oi/rev:.1%}", "Operating Margin"), (f"{otd:.1%}", "On-Time Delivery"), (f"{rev/bud.RevenueBudget.sum():.0%}", "Revenue vs Budget")])
a1, a2, a3 = fig.add_axes([.05, .45, .42, .3]), fig.add_axes([.56, .45, .4, .3]), fig.add_axes([.14, .07, .33, .27])
m = s.groupby("Month").Revenue.sum(); a1.plot(m.index, m.values, color=BLUE, lw=2); a1.yaxis.set_major_formatter(M)
a1.set_title("Monthly revenue"); a1.annotate(f"{m.max()/1e6:.2f}M peak", (m.idxmax(), m.max()), xytext=(8, -2), textcoords="offset points", fontsize=8, color="#666")
yr = s.groupby("Year").Revenue.sum(); a2.bar(yr.index.astype(str), yr.values, color=BLUE, width=.4); a2.yaxis.set_major_formatter(M)
for x, v in zip(yr.index.astype(str), yr.values): a2.text(x, v, f"${v/1e6:.1f}M", ha="center", va="bottom", fontsize=9)
a2.set_title("Revenue by year (2025 = Jan–Nov)")
reg = s.groupby("Region").Revenue.sum().sort_values(); a3.barh(reg.index, reg.values, color=BLUE, height=.5); a3.xaxis.set_major_formatter(M); a3.set_title("Revenue by region")
for y, v in enumerate(reg.values): a3.text(v, y, f" ${v/1e6:.1f}M", va="center", fontsize=8)
a4 = fig.add_axes([.56, .07, .4, .27]); cat = s.groupby("Category")[["Revenue", "GrossProfit"]].sum().assign(GM=lambda d: d.GrossProfit / d.Revenue * 100).sort_values("GM")
a4.barh(cat.index, cat.GM, color=AQUA, height=.5); a4.set_title("Gross margin % by category")
for y, v in enumerate(cat.GM): a4.text(v, y, f" {v:.1f}%", va="center", fontsize=8)
fig.savefig(OUT / "1_executive_summary.png", dpi=130); plt.close(fig)

# ---- Page 2: Finance deep dive ----
fig, ax = plt.subplots(2, 2, figsize=(14, 8.5), constrained_layout=True); fig.suptitle("Finance — Deep Dive", x=.02, ha="left", fontsize=17, weight="bold")
rb = s.groupby("Region").Revenue.sum().to_frame("Actual").join(bud.groupby("Region").RevenueBudget.sum()); rb["Var"] = rb.Actual - rb.RevenueBudget
ax[0, 0].bar(rb.index, rb.Var, color=[AQUA if v >= 0 else ORANGE for v in rb.Var], width=.5); ax[0, 0].axhline(0, color=INK, lw=.8)
ax[0, 0].yaxis.set_major_formatter(M2); ax[0, 0].set_title("Revenue vs budget variance by region (above 0 = ahead of budget)"); ax[0, 0].tick_params(axis="x", labelsize=8)
od = opex.groupby("Department").OPEX.sum().sort_values(); ax[0, 1].barh(od.index, od.values, color=BLUE, height=.5); ax[0, 1].xaxis.set_major_formatter(M); ax[0, 1].set_title("OPEX by department")
for y, v in enumerate(od.values): ax[0, 1].text(v, y, f" ${v/1e6:.2f}M", va="center", fontsize=8)
cm = capex.set_index("MonthStart").CAPEX; ax[1, 0].bar(cm.index, cm.values, width=20, color=BLUE); ax[1, 0].yaxis.set_major_formatter(M2); ax[1, 0].set_title("CAPEX by month")
pm = s.groupby("Month")[["GrossProfit"]].sum().join(opex.groupby("MonthStart").OPEX.sum().rename("OPEX")); pm["OI"] = pm.GrossProfit - pm.OPEX
ax[1, 1].plot(pm.index, pm.GrossProfit, color=BLUE, lw=2, label="Gross profit"); ax[1, 1].plot(pm.index, pm.OI, color=ORANGE, lw=2, label="Operating income")
ax[1, 1].yaxis.set_major_formatter(M2); ax[1, 1].legend(frameon=False, fontsize=8); ax[1, 1].set_title("Profitability trend")
fig.savefig(OUT / "2_finance_deep_dive.png", dpi=130); plt.close(fig)

# ---- Page 3: Operations & supply ----
fig, ax = plt.subplots(2, 2, figsize=(14, 8.5), constrained_layout=True); fig.suptitle("Operations & Supply", x=.02, ha="left", fontsize=17, weight="bold")
ro = (o.groupby("Region").DeliveredOnTime.mean() * 100).sort_values(); ax[0, 0].barh(ro.index, ro.values, color=BLUE, height=.5); ax[0, 0].axvline(95, color=ORANGE, ls="--", lw=1.2)
ax[0, 0].text(95, -.45, "95% target", color=ORANGE, fontsize=8, ha="right"); ax[0, 0].set_xlim(0, 100); ax[0, 0].set_title("On-time delivery % by region")
for y, v in enumerate(ro.values): ax[0, 0].text(v, y, f" {v:.1f}%", va="center", fontsize=8)
om = o.assign(M=o.OrderDate.dt.to_period("M").dt.to_timestamp()).groupby("M").DeliveredOnTime.mean() * 100
ax[0, 1].plot(om.index, om.values, color=BLUE, lw=2); ax[0, 1].set_ylim(0, 100); ax[0, 1].set_title("On-time delivery % by month")
so = inv.groupby("Supplier").SupplierOTIF.mean().mul(100).sort_values(); ax[1, 0].barh(so.index, so.values, color=AQUA, height=.5); ax[1, 0].set_title("Supplier OTIF %")
for y, v in enumerate(so.values): ax[1, 0].text(v, y, f" {v:.0f}%", va="center", fontsize=8)
bk = inv.merge(prod[["ProductID", "Category"]], on="ProductID").pivot_table(index="Category", columns="MonthStart", values="BackorderQty", aggfunc="sum")
im = ax[1, 1].imshow(bk.values, aspect="auto", cmap="Blues"); ax[1, 1].set_yticks(range(len(bk.index)), bk.index); ax[1, 1].grid(False)
ax[1, 1].set_xticks(range(0, bk.shape[1], 3), [d.strftime("%b %y") for d in bk.columns[::3]], fontsize=8); ax[1, 1].set_title("Backorder quantity by category and month"); fig.colorbar(im, ax=ax[1, 1], shrink=.8)
fig.savefig(OUT / "3_operations_supply.png", dpi=130); plt.close(fig)
