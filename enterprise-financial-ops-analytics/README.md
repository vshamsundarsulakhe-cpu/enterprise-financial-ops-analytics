# Enterprise Financial & Operational Performance Analytics

An end-to-end analytics project that consolidates **finance, sales, operations, inventory and customer** data into one star-schema model and reports the KPIs executives actually track: revenue, gross profit, operating income, budget variance, on-time delivery and supplier OTIF.

The dataset is **synthetic** (generated with a fixed seed so results are reproducible) and modelled on a mid-size hardware and software reseller selling Laptops, Mobiles, Accessories and Software across four regions, Jan 2024 – Nov 2025.

## Business questions
1. How are revenue, gross margin and operating margin trending, and are we on budget?
2. Which regions and product categories drive profit?
3. Where is operating spend going (OPEX by department, CAPEX by month)?
4. Where is delivery performance weakest, and which suppliers are dragging it down?
5. Which product categories carry the most backorder risk?

## Key findings
| KPI | Value |
|---|---|
| Total revenue | $24.9M |
| Gross profit / margin | $7.6M / 30.3% |
| Operating income / margin | $3.5M / 14.1% |
| Revenue vs budget | 96.9% (behind plan overall) |
| On-time delivery | 72.5% vs a 95% target |
| Supplier OTIF | 77.9% |

- **Software** earns a 63% gross margin versus 23% for Mobiles, so mix matters more than volume.
- **Enterprise** customers produce about 69% of revenue from 20% of accounts, so concentration risk is real.
- **North America** has the lowest on-time delivery (about 59%) and **APAC** the best (about 90%); no region meets the 95% target.
- **Supplier A** delivers 96% OTIF; Suppliers D and E sit below 70%.
- **Laptops** carry the largest backorder quantities every month.

## Dashboard
| Executive summary | Finance deep dive | Operations & supply |
|---|---|---|
| ![](dashboard/1_executive_summary.png) | ![](dashboard/2_finance_deep_dive.png) | ![](dashboard/3_operations_supply.png) |

## Data model (star schema)
- **Dimensions:** `dim_date`, `dim_customer`, `dim_product`
- **Facts:** `fact_sales`, `fact_orders`, `fact_inventory`, `fact_opex`, `fact_capex`, `fact_budget`
- Relationships: `fact_sales[CustomerID]` → `dim_customer`, `fact_sales[ProductID]` → `dim_product`, `fact_sales[OrderDate]` → `dim_date[Date]`, `fact_orders[SalesID]` → `fact_sales[SalesID]`, monthly facts on `MonthStart` → `dim_date[MonthStart]`.

## Repo layout
```
data/        CSVs of the star schema
scripts/     generate_data.py (builds the data), analyze.py (KPIs + dashboard images)
dax/         measures.dax (all KPI measures for Power BI)
dashboard/   dashboard images and kpi_summary.csv
```

## Run it
```bash
pip install pandas numpy matplotlib
python scripts/generate_data.py
python scripts/analyze.py
```

## Rebuild in Power BI
Get Data → Folder/CSV → load everything in `data/`, create the relationships above, then paste the measures from `dax/measures.dax`.

## Tools
Python (pandas, NumPy, Matplotlib), DAX, Power BI.

## Credit
The report layout (Executive Summary, Finance Deep Dive, Operations & Supply) was inspired by [Hassan0397/Enterprise-Financial-Operational-Performance-Dashboard-Power-BI](https://github.com/Hassan0397/Enterprise-Financial-Operational-Performance-Dashboard-Power-BI). The dataset, code and analysis here are new.
