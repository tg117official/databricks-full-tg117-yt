# 12.03 — Gold, orchestration and reporting

**Free Edition**

## Should all 1,000 valid lines count as sales?

Two analysts query the same Silver table. Their totals differ by **691,600.00**. All the lines passed the quality checks, but **98** belong to cancelled orders.

| Which lines? | Count | Value at the order price |
|---|---:|---:|
| All valid lines | 1,000 | 6,800,990.00 |
| Cancelled | 98 | 691,600.00 |
| **Included in revenue** | **902** | **6,109,390.00** |

**Gold** applies the business rule once. Every cancelled line stays in the detail table with zero revenue.

## Choose a model for the report

A **fact** records an event such as an order line. A **dimension** describes it, such as the customer or product. The **grain** tells you what one row represents.

![A star joins the sales fact to customer, product and date dimensions. The project joins Silver data into sales and summarizes 902 included lines over 30 days.](assets/sales-models.svg)

| Design choice | Star schema | One big table (OBT) |
|---|---|---|
| When to join | In the report query | Once when you build `sales` |
| If a city needs correcting | Update one dimension row | Update or rebuild affected sales rows |
| Useful for | Teams that share dimensions | A report that needs one simple source |

Some teams use a star to build wide tables. Here you build only the **OBT** and its daily summary as Delta tables. Each row in `sales` is one order line. Each row in `daily_sales` is one day.

## What you need

- The same Free Edition workspace and `cedarcart` catalog used in 12.01.
- The Silver tables from [12.02](../02_silver_and_data_quality/lesson.md): 100 customers, 50 products, and 1,000 order lines. Run 12.01 and 12.02 first.
- A new notebook. For a cell marked SQL below, switch the cell language to **SQL**.
- Access to a SQL warehouse and permission to import notebooks, create a Lakeflow job and build a dashboard.

## Exercise

### Step 1 — Let each report join Silver

**Work in** · Notebook · **Cells 01–02**

Revenue for each included line is `quantity * unit_price`. Follow order `O00001`.

| Line | Quantity × unit price | Revenue |
|---|---:|---:|
| 1 | 1 × 3,340.00 | 3,340.00 |
| 2 | 3 × 2,630.00 | 7,890.00 |
| 3 | 4 × 1,120.00 | 4,480.00 |
| **Order total** | | **15,710.00** |

Both queries below look reasonable. Compare their totals.

1. Run **Cell 01 · Revenue from all lines**

```sql
SELECT SUM(quantity * unit_price) AS revenue
FROM cedarcart.cedarcart_silver.orders;
```

**Expected:** 6,800,990.00.

2. Run **Cell 02 · Revenue without cancelled lines**

```sql
SELECT SUM(quantity * unit_price) AS revenue
FROM cedarcart.cedarcart_silver.orders
WHERE status <> 'cancelled';
```

**Expected:** 6,109,390.00. The business rule is that a cancelled order is not revenue, so this is the number to publish.

### Step 2 — Build one sales table

**Work in** · Notebook · **Cells 03–04**

The fix is to write the joins and the revenue rule once. `sales` keeps all 1,000 lines, including cancelled ones, and adds a `revenue` column that is 0 for a cancelled line.

Predict: will the joins change the number of rows?

1. Run **Cell 03 · Create the sales table**

```sql
CREATE OR REPLACE TABLE cedarcart.cedarcart_gold.sales AS
SELECT o.order_id,
       o.order_line,
       CAST(o.order_ts AS DATE) AS order_date,
       o.status,
       o.customer_id,
       concat_ws(' ', c.first_name, c.last_name) AS customer_name,
       c.city,
       o.product_id,
       p.product_name,
       p.category,
       o.quantity,
       o.unit_price,
       CAST(CASE WHEN o.status = 'cancelled' THEN 0
                 ELSE o.quantity * o.unit_price END AS DECIMAL(12,2)) AS revenue
FROM cedarcart.cedarcart_silver.orders o
JOIN cedarcart.cedarcart_silver.customers c ON o.customer_id = c.customer_id
JOIN cedarcart.cedarcart_silver.products p ON o.product_id = p.product_id;
```

2. Run **Cell 04 · Check one row per order line**

```sql
SELECT COUNT(*) AS rows,
       COUNT(DISTINCT order_id, order_line) AS order_lines,
       SUM(revenue) AS revenue
FROM cedarcart.cedarcart_gold.sales;
```

**Expected:** 1,000 rows, 1,000 order lines, and revenue of 6,109,390.00. The row count and distinct line count agree. Check for missing keys separately.

> [!IMPORTANT]
> A join repeats rows when the other side has two rows for one key. Silver keeps one row per customer and product, so this join is safe.

### Step 3 — Summarize sales by day

**Work in** · Notebook · **Cells 05–06**

A dashboard asks for daily totals many times. `daily_sales` stores them, with one row per day. It is built from `sales`, so it uses the same revenue rule.

2 November has 29 lines, of which 4 are cancelled. The summary counts the other 25 lines, which belong to 12 orders and total 161,330.00.

1. Run **Cell 05 · Create the daily sales table**

```sql
CREATE OR REPLACE TABLE cedarcart.cedarcart_gold.daily_sales AS
SELECT order_date,
       COUNT(DISTINCT order_id) AS orders,
       COUNT(*) AS order_lines,
       SUM(quantity) AS units,
       SUM(revenue) AS revenue
FROM cedarcart.cedarcart_gold.sales
WHERE status <> 'cancelled'
GROUP BY order_date;
```

2. Run **Cell 06 · Show the first two days**

```sql
SELECT * FROM cedarcart.cedarcart_gold.daily_sales
ORDER BY order_date
LIMIT 2;
```

**Expected:**

| order_date | orders | order_lines | revenue |
|---|---:|---:|---:|
| 2026-11-01 | 23 | 44 | 282,830.00 |
| 2026-11-02 | 12 | 25 | 161,330.00 |

### Step 4 — Prove the totals match

**Work in** · Notebook · **Cell 07**

A summary is only useful if it agrees with its source. This query compares Silver with both Gold tables.

1. Run **Cell 07 · Compare Silver with Gold**

```sql
SELECT 'silver' AS source, COUNT(*) AS order_lines, SUM(quantity * unit_price) AS revenue
FROM cedarcart.cedarcart_silver.orders WHERE status <> 'cancelled'
UNION ALL
SELECT 'gold.sales', COUNT(*), SUM(revenue)
FROM cedarcart.cedarcart_gold.sales WHERE status <> 'cancelled'
UNION ALL
SELECT 'gold.daily_sales', SUM(order_lines), SUM(revenue)
FROM cedarcart.cedarcart_gold.daily_sales;
```

**Expected:** all three rows show **902 lines** and **6,109,390.00**. This query compares totals. The daily table covers 30 days. Check one date against Silver as well. Matching grand totals alone can hide a value assigned to the wrong day.

### Step 5 — Automate the build

**Work in** · Workspace → your folder → create `cedarcart_job`

The tables already exist. **Lakeflow Jobs** lets you repeat the build without running the notebooks by hand. Leave the three input files where they are.

```mermaid
flowchart TD
    B["bronze · load new files"] --> S["silver · check and clean"]
    S --> G["gold · build sales tables"]
    G --> Q["check_quality · counts"]
    G --> R["check_revenue · totals"]
```

Download the raw notebook files below. In `cedarcart_job` use **Import** to add them. Then choose **Jobs & Pipelines → Create → Job** and name it `cedarcart_daily`.

Create a **Notebook** task for each row. Use **Workspace** as the source, browse to the imported notebook and select **Serverless**. Save each task before adding the next one.

| Task | Notebook | Depends on |
|---|---|---|
| `bronze` | [01_ingest_bronze.py](../../../projects/cedarcart/notebooks/bronze/01_ingest_bronze.py) | None |
| `silver` | [02_build_silver.py](../../../projects/cedarcart/notebooks/silver/02_build_silver.py) | `bronze` |
| `gold` | [03_build_gold.py](../../../projects/cedarcart/notebooks/gold/03_build_gold.py) | `silver` |
| `check_quality` | [10_check_quality.py](../../../projects/cedarcart/orchestration/10_check_quality.py) | `gold` |
| `check_revenue` | [11_check_revenue.py](../../../projects/cedarcart/orchestration/11_check_revenue.py) | `gold` |

Choose **Run now**. Open **Runs** and select each check in the graph. Both can run once `gold` finishes.

| Task | Expected output |
|---|---|
| `check_quality` | `silver: 1000 quarantine: 20` |
| `check_revenue` | `silver: 6109390.00 gold: 6109390.00` |

The checks run **after** Gold is written. To block Gold when too few rows arrive, make `check_quality` depend on `silver` and make `gold` depend on `check_quality`. Leave the revenue comparison after Gold.

### Step 6 — Check the sales dashboard

**Work in** · New → Dashboard → **Data** → **Add SQL dataset**

Name the dashboard `CedarCart sales` and choose a SQL warehouse. Run this query and name the dataset `sold_lines`.

**Cell 08 · Sales dataset**

```sql
SELECT order_date, category, city, status, order_id, quantity, revenue
FROM cedarcart.cedarcart_gold.sales
WHERE status <> 'cancelled';
```

**Expected** · 902 rows. In the page tab, select **Add a visualization** for each chart. Use `sold_lines` and **Sum of revenue** for all three.

| Chart | Group by | Expected result |
|---|---|---|
| Counter | No grouping | 6,109,390 |
| Line | `order_date` by day | 30 points |
| Bar | `category` | Five bars, with Electronics highest |

![November sales dashboard with total revenue, daily trend and category comparison.](assets/november-sales.svg)

Add a **Multiple values** filter on `sold_lines.category`. Select **Books**. The counter should read **1,294,280** and the daily trend should update. Clear the filter. The counter should match the job’s revenue check again.

<details>
<summary><b>Investigate the 20 rejected lines and check the running total</b></summary>

**Work in** · Python notebook

**Cell 09 · Report quarantined rows by reason**

```python
display(spark.sql("""
    SELECT dq_reason, COUNT(*) AS rows
    FROM cedarcart.cedarcart_silver.orders_quarantine
    GROUP BY dq_reason ORDER BY dq_reason
"""))
```

**Expected** · Four reasons with five lines each. In **SQL Editor**, try the [project SQL queries](../../../projects/cedarcart/analytics/analytics_queries.sql). Run one statement at a time. Compare the results with the dashboard after clearing the filter.

| Query | Expected |
|---|---|
| All lines in `sales` | 1,000 rows, including cancelled lines with zero revenue |
| Revenue by category | Electronics first at 1,444,570 |
| Running revenue by day | 30 rows ending at 6,109,390 |
| Top three products per category | Up to three rows per category |
| `category_sales` view | Five categories totalling 6,109,390 |

</details>

<details>
<summary><b>Restart the lab</b></summary>

`CREATE OR REPLACE` rebuilds each table, so you can run every cell again. Only remove the Gold tables after you finish using the dashboard and job. If you created the optional category view, run `DROP VIEW IF EXISTS cedarcart.cedarcart_gold.category_sales;` in SQL Editor first.

**Cell 10 · Drop the Gold tables**

```python
for table in ["sales", "daily_sales"]:
    spark.sql(f"DROP TABLE IF EXISTS cedarcart.cedarcart_gold.{table}")
```

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. What does one row of `daily_sales` stand for?
2. Why does `sales` keep cancelled lines?
3. Which check shows that a join did not repeat rows?

</details>

<details>
<summary><b>Why a table and not a view?</b></summary>

A view runs the joins each time someone queries it. A table stores the result, which suits data that is read often and rebuilt on a schedule. Materialized views store the result and refresh it for you.

</details>

<details>
<summary><b>Why use DECIMAL for money?</b></summary>

`DOUBLE` stores approximate values, so long sums can differ by small amounts. `DECIMAL(12,2)` stores exact amounts with two decimal places.

</details>

## References

- [CREATE TABLE AS SELECT](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-table-using)
- [Medallion architecture](https://docs.databricks.com/aws/en/lakehouse/medallion)
- [Dimensional modeling on Databricks](https://docs.databricks.com/aws/en/transform/data-modeling)
- [Lakeflow Jobs](https://docs.databricks.com/aws/en/jobs/)
- [Create a dashboard](https://docs.databricks.com/aws/en/dashboards/tutorials/create-dashboard)

---

[Course map](../../../README.md) · [CedarCart files](../../../projects/cedarcart/README.md)
