# CedarCart — E-commerce data engineering on Databricks

Start here with a Free Edition workspace. Chapter 12 brings files, Delta tables, Lakeflow Jobs and an AI/BI dashboard together. No earlier course tables are needed.

1. [12.01 · Setup and Bronze](../../chapters/12_medallion_architecture/01_architecture_and_bronze/lesson.md) — upload the files and check that a retry leaves the counts unchanged.
2. [12.02 · Silver](../../chapters/12_medallion_architecture/02_silver_and_data_quality/lesson.md) — remove ten repeats and investigate twenty rejected order lines.
3. [12.03 · Gold, orchestration and reporting](../../chapters/12_medallion_architecture/03_gold_and_data_modeling/lesson.md) — build daily totals, run the job and check the dashboard.

Use the lesson cells to work through each step or use the equivalent notebooks below. Create the `cedarcart` catalog once, then run setup.

<details>
<summary><b>Create the cedarcart catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `cedarcart` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `cedarcart`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

```mermaid
flowchart TD
    B["3 CSV files → Bronze · 1,030 order lines"]
    B --> C["Silver · 1,000 valid lines"]
    C --> Q["Check at least 1,000 accepted lines"]
    Q --> D["Gold · 902 included lines"]
    D --> E["November revenue · 6,109,390"]
```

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
3. In **Catalog**, open `cedarcart` > `cedarcart_raw` > `source_files`. Upload each CSV file into the folder with the same name.
4. Run **Cell 03**. Each source should show `OK`.

## Pipeline notebooks

Run these five notebooks in order after setup. In Lakeflow Jobs, make each task depend on the one above it. Keep **Run if** set to **All succeeded**.

| Notebook | What it does |
|---|---|
| `notebooks/bronze/01_ingest_bronze.py` | Loads the files into Bronze with `COPY INTO` |
| `notebooks/silver/02_build_silver.py` | Cleans, checks, and quarantines |
| `orchestration/10_check_quality.py` | Stops the job before Gold if fewer than 1,000 order lines pass |
| `notebooks/gold/03_build_gold.py` | Builds `sales` and `daily_sales` |
| `orchestration/11_check_revenue.py` | Compares Gold revenue with Silver, used as a job task |

After both checks pass, open the dashboard steps in [12.03](../../chapters/12_medallion_architecture/03_gold_and_data_modeling/lesson.md). Use `sold_lines` for revenue and `line_counts` for the two line counts.

Business queries for the Gold tables are in [analytics_queries.sql](analytics/analytics_queries.sql).
