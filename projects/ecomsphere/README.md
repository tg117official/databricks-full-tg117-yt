# EcomSphere — E-commerce data engineering on Databricks

One project that grows across the course: Customers, Products, and Orders move from raw files to Bronze, Silver (with quarantine), Gold, and a sales dashboard.

## Source data

Three synthetic files in `datasets/`. Running `generate_datasets.py` again writes the same files.

| File | One row is | Rows |
|---|---|---:|
| `customers.csv` | A version of a customer | 105 |
| `products.csv` | A product | 52 |
| `orders.csv` | An order line: one product on an order | 1,030 |

## Setup

1. Import `setup/00_setup.py` into your Free Edition workspace.
2. Run **Cell 01** and **Cell 02**.
3. In **Catalog**, open `workspace` > `ecomsphere_raw` > `source_files`. Upload each CSV file into the folder with the same name.
4. Run **Cell 03**. Each source should show `OK`.

## Pipeline notebooks

Run them in this order, after the setup.

| Notebook | What it does |
|---|---|
| `notebooks/bronze/01_ingest_bronze.py` | Loads the files into Bronze with `COPY INTO` |
| `notebooks/silver/02_build_silver.py` | Cleans, checks, and quarantines |
| `notebooks/gold/03_build_gold.py` | Builds `sales` and `daily_sales` |
| `orchestration/10_check_quality.py` | Checks row counts; used as a job task |
| `orchestration/11_check_revenue.py` | Compares Gold revenue with Silver; used as a job task |

Business queries for the Gold tables are in `analytics/analytics_queries.sql`.
