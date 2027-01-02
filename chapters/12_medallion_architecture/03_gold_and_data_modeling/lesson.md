# 12.03 — Gold, orchestration and reporting

**Free Edition**

## Part A · Build the Gold tables

**Gold** gives everyone the same rule for calculating revenue. At CedarCart, a cancelled order contributes zero, even when its date, product and quantity are valid.

```mermaid
flowchart TD
    S["Silver · 1,000 valid lines"] --> G["Gold sales · keep all 1,000"]
    G --> C["98 cancelled lines<br/>Revenue = 0"]
    G --> A["902 included lines<br/>Quantity × order price"]
    A --> D["Daily sales · 30 days"]
    style S fill:#e7ecf2,stroke:#60758c,color:#1d3549
    style G fill:#fff1b8,stroke:#a67b0b,color:#574000
    style D fill:#d6f1e9,stroke:#20776c,color:#12344b
```

### Why can two reports disagree?

Two analysts query the same Silver table. Their totals differ by **691,600.00**. All the lines passed the quality checks, but **98** belong to cancelled orders.

| Which lines? | Count | Value at the order price |
|---|---:|---:|
| All valid lines | 1,000 | 6,800,990.00 |
| Cancelled | 98 | 691,600.00 |
| **Included in revenue** | **902** | **6,109,390.00** |

Look at `O00276`, line 1. Three items at 2,890 give a line value of 8,670. The order was cancelled, so the revenue for this line is **0**. The other 97 cancelled lines explain the rest of the difference.

### Choose a model for the report

A **fact** records an event such as an order line. A **dimension** describes it, such as the customer or product. The **grain** tells you what one row represents.

![A star joins the sales fact to customer, product and date dimensions. The project joins Silver data into sales and summarizes 902 included lines over 30 days.](assets/sales-models.svg)

| Design choice | Star schema | One big table (OBT) |
|---|---|---|
| When to join | In the report query | Once when you build `sales` |
| If a city needs correcting | Update one dimension row | Update or rebuild affected sales rows |
| Useful for | Teams that share dimensions | A report that needs one simple source |

Some teams use a star to build wide tables. Here you build only the **OBT** and its daily summary as Delta tables. Each row in `sales` is one order line. Each row in `daily_sales` is one day.

A daily total is useful for a trend chart. It loses the product category, though. To filter the chart by category later, use the detailed `sales` table.

## What you need

- The same Free Edition workspace and `cedarcart` catalog used in 12.01.
- The Silver tables from [12.02](../02_silver_and_data_quality/lesson.md): 100 customers, 50 products, and 1,000 order lines. Run 12.01 and 12.02 first.
- A new notebook. For a cell marked SQL below, switch the cell language to **SQL**.
- Access to a SQL warehouse and permission to import notebooks, create a Lakeflow job and build a dashboard.

### Step 1 — Compare two totals from Silver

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

**Expected** · 6,800,990.00.

2. Run **Cell 02 · Revenue without cancelled lines**

```sql
SELECT SUM(quantity * unit_price) AS revenue
FROM cedarcart.cedarcart_silver.orders
WHERE status <> 'cancelled';
```

**Expected** · 6,109,390.00. The business rule is that a cancelled order is not revenue, so this is the number to publish.

### Step 2 — Build one sales table

**Work in** · Notebook · **Cells 03–04**

The fix is to write the joins and the revenue rule once. `sales` keeps all 1,000 lines, including cancelled ones, and adds a `revenue` column that is 0 for a cancelled line.

If each product and customer ID matches once, how many rows should the joins return?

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

**Expected** · 1,000 rows, 1,000 order lines, and revenue of 6,109,390.00. The row count and distinct line count agree. Check for missing keys separately.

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

**Expected**

| order_date | orders | order_lines | units | revenue |
|---|---:|---:|---:|---:|
| 2026-11-01 | 23 | 44 | 112 | 282,830.00 |
| 2026-11-02 | 12 | 25 | 59 | 161,330.00 |

On November 2, twelve orders contained 25 lines. Some lines had a quantity above one, so the total was 59 units.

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

**Expected** · all three rows show **902 lines** and **6,109,390.00**. This query compares totals. The daily table covers 30 days. Check one date against Silver as well. Matching grand totals alone can hide a value assigned to the wrong day.

## Part B · Run the five notebooks as a job

### Step 5 — Check Silver before building Gold

**Work in** · Workspace → your folder → create a folder called `cedarcart_job`

You built the tables once by hand. **Lakeflow Jobs** can repeat that work. Leave the three CSV files in the volume. The job starts with the Bronze load, so you only need to do the upload once.

```mermaid
flowchart TD
    B["1 · Bronze load"] --> S["2 · Clean Silver"]
    S --> Q["3 · At least 1,000 lines?"]
    Q -->|Yes| G["4 · Build Gold tables"]
    Q -->|No| X["Stop before Gold"]
    G --> R["5 · Revenue totals match?"]
    style G fill:#fff1b8,stroke:#a67b0b,color:#574000
    style X fill:#fce3da,stroke:#b05a3a,color:#7d301a
```

Each numbered box is a **notebook task**. Both checks raise an error if they fail. After the job succeeds, you can open or refresh the dashboard.

Download the raw notebook files below. In `cedarcart_job` use **Import** to add them. Then choose **Jobs & Pipelines → Create → Job** and name it `cedarcart_daily`.

Create a **Notebook** task for each row. Use **Workspace** as the source, browse to the imported notebook and select **Serverless**. Save each task before adding the next one.

| Task | Notebook | Depends on |
|---|---|---|
| `bronze` | [01_ingest_bronze.py](../../../projects/cedarcart/notebooks/bronze/01_ingest_bronze.py) | None |
| `silver` | [02_build_silver.py](../../../projects/cedarcart/notebooks/silver/02_build_silver.py) | `bronze` |
| `check_quality` | [10_check_quality.py](../../../projects/cedarcart/orchestration/10_check_quality.py) | `silver` |
| `gold` | [03_build_gold.py](../../../projects/cedarcart/notebooks/gold/03_build_gold.py) | `check_quality` |
| `check_revenue` | [11_check_revenue.py](../../../projects/cedarcart/orchestration/11_check_revenue.py) | `gold` |

Check the **Depends on** column against the graph. Leave **Run if** at **All succeeded**. Keep the default `min_order_lines` of 1,000 in the quality notebook. It is the minimum for these sample files.

Choose **Run now**. Open **Runs**, select the latest run and open each check to see its output.

| Task | Expected output |
|---|---|
| `check_quality` | `silver: 1000 quarantine: 20` |
| `check_revenue` | `silver: 6109390.00 gold: 6109390.00` |

The first check prints both counts and tests the minimum number of valid lines. The second compares the revenue from Silver with the daily Gold total.

<details>
<summary><b>What if a task fails?</b></summary>

Open the failed task and read its output before starting another run.

- **Silver fails** · Check Cell 10A in the Silver lesson. Look for missing rows or repeated matches.
- **Only 999 lines pass** · The quality task fails. Gold is skipped. An older Gold table may still be visible. Check the input files and the rejected rows before starting again.
- **Revenue differs** · Gold has already been written. Compare the three results from Cell 07, then check one day at a time. Wait to refresh the report until the totals agree.

</details>

## Part C · Explore sales in a dashboard

### Step 6 — Show revenue and line counts

**Work in** · New → Dashboard → **Data** → **Add SQL dataset**

Name the dashboard `CedarCart sales` and choose a SQL warehouse. Run this query and name the dataset `sold_lines`.

**Cell 08 · Sales dataset**

```sql
SELECT order_date, category, city, status, order_id, quantity, revenue
FROM cedarcart.cedarcart_gold.sales
WHERE status <> 'cancelled';
```

**Expected** · 902 rows. This dataset contains the lines that earned revenue. The cancelled lines are missing by design, so we need a second query to count them.

In **Data**, add another SQL dataset called `line_counts`. Group by category so the same filter can update both datasets.

**Cell 08A · Count both kinds of order line**

```sql
SELECT category,
       SUM(CASE WHEN status <> 'cancelled' THEN 1 ELSE 0 END) AS included_lines,
       SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) AS cancelled_lines
FROM cedarcart.cedarcart_gold.sales
GROUP BY category;
```

**Expected** · Five rows, one per category. Books has 204 included lines and 23 cancelled lines.

On the dashboard page, choose **Add a visualization** for each row below. Set the calculation to **Sum** for every value.

| Chart | Dataset | Value | Group by |
|---|---|---|---|
| Revenue counter | `sold_lines` | `revenue` | None |
| Included lines counter | `line_counts` | `included_lines` | None |
| Cancelled lines counter | `line_counts` | `cancelled_lines` | None |
| Daily line chart | `sold_lines` | `revenue` | `order_date` by day |
| Category bar chart | `sold_lines` | `revenue` | `category` |

![November revenue of 6,109,390, 902 included lines and 98 cancelled lines above the daily trend and five categories.](assets/november-sales.svg)

### Step 7 — Check that the charts agree

1. Choose **Add a filter (field/parameter)** and select **Multiple values**. Name it **Category**.
2. In **Fields**, add `sold_lines.category` and `line_counts.category` to this filter.
3. Select **Books**. Check all three counters, the daily trend and the bar chart. Then clear the filter.

| Selection | Revenue | Included lines | Cancelled lines |
|---|---:|---:|---:|
| All categories | 6,109,390 | 902 | 98 |
| Books | 1,294,280 | 204 | 23 |

If revenue changes but the line counts stay the same, check the second filter field. With the filter cleared, look for **30 days**, **five bars** and **Electronics** at the top. The revenue counter should match the job’s revenue check.

## Trace the number back to its source

```mermaid
flowchart TD
    A["Three CSV files in a volume"] --> B["Bronze · 1,030 order lines"]
    B --> C["Silver · 1,000 accepted"]
    B --> X["10 repeats and 20 rejected"]
    C --> G["Gold sales · 1,000 lines<br/>98 cancelled lines earn zero"]
    G --> H["Daily summary<br/>Revenue check"]
    G --> I["Dashboard<br/>Revenue and line counts"]
    style H fill:#ddf3ef,stroke:#19736a,color:#12344b
    style I fill:#ddf3ef,stroke:#19736a,color:#12344b
```

The job uses `daily_sales` to verify revenue. The dashboard uses `sales` so you can still filter by category. Both should give **6,109,390** for the month.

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

- [Task dependencies and success rules](https://docs.databricks.com/aws/en/jobs/run-if)
- [Dashboard filters](https://docs.databricks.com/aws/en/dashboards/manage/filters)
- [CREATE TABLE AS SELECT](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-table-using)
- [Medallion architecture](https://docs.databricks.com/aws/en/lakehouse/medallion)
- [Dimensional modeling on Databricks](https://docs.databricks.com/aws/en/transform/data-modeling)
- [Lakeflow Jobs](https://docs.databricks.com/aws/en/jobs/)
- [Create a dashboard](https://docs.databricks.com/aws/en/dashboards/tutorials/create-dashboard)

---

[Course map](../../../README.md) · [CedarCart files](../../../projects/cedarcart/README.md)
