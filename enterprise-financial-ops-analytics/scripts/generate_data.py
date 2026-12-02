"""Generate the synthetic star-schema dataset used in this project.
Run: python scripts/generate_data.py   (writes CSVs into ../data)
Fixed seed => identical output every run."""
import numpy as np, pandas as pd
from pathlib import Path

rng = np.random.default_rng(42)
OUT = Path(__file__).resolve().parent.parent / "data"
OUT.mkdir(exist_ok=True)

# ---------- dim_date ----------
dates = pd.date_range("2024-01-01", "2025-12-31")
dim_date = pd.DataFrame({"Date": dates, "Year": dates.year, "Quarter": "Q" + dates.quarter.astype(str),
                         "MonthNum": dates.month, "Month": dates.strftime("%b"),
                         "MonthStart": dates.to_period("M").to_timestamp()})

# ---------- dim_customer ----------
geo = {"North America": ["United States", "Canada", "Mexico"],
       "Europe": ["Germany", "United Kingdom", "France", "Spain"],
       "APAC": ["India", "Australia", "Japan", "Singapore"],
       "Middle East & Africa": ["UAE", "Egypt", "South Africa"]}
rows = []
for i in range(1, 151):
    region = rng.choice(list(geo), p=[.34, .26, .28, .12])
    rows.append((f"C{i:03d}", f"Customer {i:03d}", rng.choice(["Enterprise", "Mid-Market", "SMB"], p=[.2, .35, .45]),
                 rng.choice(geo[region]), region))
dim_customer = pd.DataFrame(rows, columns=["CustomerID", "CustomerName", "Segment", "Country", "Region"])

# ---------- dim_product ----------
cats = {"Laptops": (900, .30), "Mobiles": (600, .26), "Accessories": (45, .42), "Software": (120, .70)}
rows = []; n = 1
for cat, (price, margin) in cats.items():
    for k in range(6):
        p = round(price * rng.uniform(.6, 1.6), 2)
        rows.append((f"P{n:03d}", f"{cat[:-1] if cat.endswith('s') else cat} {k+1}", cat, p,
                     round(p * (1 - margin * rng.uniform(.85, 1.15)), 2))); n += 1
dim_product = pd.DataFrame(rows, columns=["ProductID", "ProductName", "Category", "UnitPrice", "UnitCost"])

# ---------- fact_sales + fact_orders ----------
start, end = pd.Timestamp("2024-01-01"), pd.Timestamp("2025-11-30")
days = pd.date_range(start, end)
season = 1 + .25 * np.sin((days.month.values - 3) / 12 * 2 * np.pi) + (days.year.values - 2024) * .12
daily = rng.poisson(16 * season)
order_dates = np.repeat(days, daily)
N = len(order_dates)
cust = dim_customer.sample(N, replace=True, random_state=1,
                           weights=dim_customer.Segment.map({"Enterprise": 4, "Mid-Market": 2, "SMB": 1})).reset_index(drop=True)
prod = dim_product.sample(N, replace=True, random_state=2,
                          weights=dim_product.Category.map({"Laptops": 1.2, "Mobiles": 1.5, "Accessories": 3, "Software": 1.6})).reset_index(drop=True)
qty = np.where(cust.Segment == "Enterprise", rng.integers(3, 15, N), np.where(cust.Segment == "Mid-Market", rng.integers(1, 8, N), rng.integers(1, 4, N)))
disc = rng.choice([0, .05, .1], N, p=[.6, .25, .15])
price = (prod.UnitPrice * (1 - disc)).round(2)
fact_sales = pd.DataFrame({"SalesID": [f"S{i:07d}" for i in range(1, N + 1)], "OrderDate": order_dates,
                           "CustomerID": cust.CustomerID, "ProductID": prod.ProductID, "Quantity": qty,
                           "NetUnitPrice": price, "Revenue": (price * qty).round(2),
                           "COGS": (prod.UnitCost * qty).round(2)})
fact_sales["GrossProfit"] = (fact_sales.Revenue - fact_sales.COGS).round(2)

# deliveries: on-time rate differs by region (APAC best, N. America weakest)
otd = {"APAC": .90, "Middle East & Africa": .80, "Europe": .70, "North America": .58}
reg = cust.Region
promised_days = rng.integers(3, 10, N)
late = rng.random(N) > reg.map(otd).values
delay = np.where(late, rng.integers(1, 7, N), -rng.integers(0, 3, N))
fact_orders = pd.DataFrame({"SalesID": fact_sales.SalesID, "CustomerID": cust.CustomerID, "OrderDate": order_dates,
                            "PromisedDate": order_dates + pd.to_timedelta(promised_days, "D"),
                            "DeliveryDate": order_dates + pd.to_timedelta(promised_days + delay, "D")})
fact_orders["DaysLate"] = (fact_orders.DeliveryDate - fact_orders.PromisedDate).dt.days.clip(lower=0)
fact_orders["DeliveredOnTime"] = (fact_orders.DaysLate == 0).astype(int)

# ---------- fact_inventory (monthly, product x supplier) ----------
months = pd.date_range("2024-01-01", "2025-11-01", freq="MS")
sup = [f"Supplier {c}" for c in "ABCDE"]
rows = []
for m in months:
    for pid, cat in zip(dim_product.ProductID, dim_product.Category):
        s = rng.choice(sup)
        base = {"Laptops": 4, "Mobiles": 3, "Accessories": 2, "Software": .5}[cat]
        stock = int(rng.poisson(base * (1.3 if m.month in (11, 12) else 1)))
        rows.append((m, pid, s, min(stock, 30), int(rng.poisson(base * 18)), int(rng.random() < {"A": .93, "B": .85, "C": .78, "D": .70, "E": .62}[s[-1]])))
fact_inventory = pd.DataFrame(rows, columns=["MonthStart", "ProductID", "Supplier", "StockOutDays", "BackorderQty", "SupplierOTIF"])

# ---------- fact_opex / fact_capex / fact_budget ----------
depts = {"Operations": .052, "Sales": .038, "IT": .030, "Finance": .022, "HR": .020}
monthly_rev = fact_sales.groupby(fact_sales.OrderDate.dt.to_period("M").dt.to_timestamp()).Revenue.sum()
rows = [(m, d, r, round(monthly_rev[m] * pct / 4 * rng.uniform(.85, 1.15), 2)) for m in monthly_rev.index for d, pct in depts.items() for r in geo]
fact_opex = pd.DataFrame(rows, columns=["MonthStart", "Department", "Region", "OPEX"])
fact_capex = pd.DataFrame({"MonthStart": monthly_rev.index,
                           "CAPEX": (monthly_rev.values * rng.uniform(.04, .10, len(monthly_rev)) * np.where(monthly_rev.index.month.isin([6, 12]), 1.8, 1)).round(2)})
reg_rev = fact_sales.merge(dim_customer, on="CustomerID").groupby([pd.Grouper(key="OrderDate", freq="MS"), "Region"]).Revenue.sum().reset_index()
reg_rev["RevenueBudget"] = (reg_rev.Revenue * rng.uniform(.9, 1.15, len(reg_rev))).round(2)
fact_budget = reg_rev.rename(columns={"OrderDate": "MonthStart"})[["MonthStart", "Region", "RevenueBudget"]]

for name, df in dict(dim_date=dim_date, dim_customer=dim_customer, dim_product=dim_product, fact_sales=fact_sales,
                     fact_orders=fact_orders, fact_inventory=fact_inventory, fact_opex=fact_opex,
                     fact_capex=fact_capex, fact_budget=fact_budget).items():
    df.to_csv(OUT / f"{name}.csv", index=False)
    print(f"{name:15s} {len(df):>7,} rows")
