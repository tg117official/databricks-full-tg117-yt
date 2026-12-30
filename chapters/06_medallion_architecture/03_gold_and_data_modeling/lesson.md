# 06.03 — Gold layer and data modeling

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

- A Databricks Free Edition workspace.
- The Silver tables from [06.02](../02_silver_and_data_quality/lesson.md): 100 customers, 50 products, and 1,000 order lines. Run 06.01 and 06.02 first.
- A new notebook. For a cell marked SQL below, switch the cell language to **SQL**.

## Exercise

### Step 1 — Approach 1 · Let each report join Silver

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
FROM workspace.ecomsphere_silver.orders;
```

**Expected:** 6,800,990.00.

2. Run **Cell 02 · Revenue without cancelled lines**

```sql
SELECT SUM(quantity * unit_price) AS revenue
FROM workspace.ecomsphere_silver.orders
WHERE status <> 'cancelled';
```

**Expected:** 6,109,390.00. The business rule is that a cancelled order is not revenue, so this is the number to publish.

### Step 2 — Approach 2 · Build one sales table

**Work in** · Notebook · **Cells 03–04**

The fix is to write the joins and the revenue rule once. `sales` keeps all 1,000 lines, including cancelled ones, and adds a `revenue` column that is 0 for a cancelled line.

Predict: will the joins change the number of rows?

1. Run **Cell 03 · Create the sales table**

```sql
CREATE OR REPLACE TABLE workspace.ecomsphere_gold.sales AS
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
FROM workspace.ecomsphere_silver.orders o
JOIN workspace.ecomsphere_silver.customers c ON o.customer_id = c.customer_id
JOIN workspace.ecomsphere_silver.products p ON o.product_id = p.product_id;
```

2. Run **Cell 04 · Check one row per order line**

```sql
SELECT COUNT(*) AS rows,
       COUNT(DISTINCT order_id, order_line) AS order_lines,
       SUM(revenue) AS revenue
FROM workspace.ecomsphere_gold.sales;
```

**Expected:** 1,000 rows, 1,000 order lines, and revenue of 6,109,390.00. Equal counts prove that no join repeated a line.

> [!IMPORTANT]
> A join repeats rows when the other side has two rows for one key. Silver keeps one row per customer and product, so this join is safe.

### Step 3 — Summarize sales by day

**Work in** · Notebook · **Cells 05–06**

A dashboard asks for daily totals many times. `daily_sales` stores them, with one row per day. It is built from `sales`, so it uses the same revenue rule.

2 November has 29 lines, of which 4 are cancelled. The summary counts the other 25 lines, which belong to 12 orders and total 161,330.00.

1. Run **Cell 05 · Create the daily sales table**

```sql
CREATE OR REPLACE TABLE workspace.ecomsphere_gold.daily_sales AS
SELECT order_date,
       COUNT(DISTINCT order_id) AS orders,
       COUNT(*) AS order_lines,
       SUM(quantity) AS units,
       SUM(revenue) AS revenue
FROM workspace.ecomsphere_gold.sales
WHERE status <> 'cancelled'
GROUP BY order_date;
```

2. Run **Cell 06 · Show the first two days**

```sql
SELECT * FROM workspace.ecomsphere_gold.daily_sales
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
FROM workspace.ecomsphere_silver.orders WHERE status <> 'cancelled'
UNION ALL
SELECT 'gold.sales', COUNT(*), SUM(revenue)
FROM workspace.ecomsphere_gold.sales WHERE status <> 'cancelled'
UNION ALL
SELECT 'gold.daily_sales', SUM(order_lines), SUM(revenue)
FROM workspace.ecomsphere_gold.daily_sales;
```

**Expected:** all three rows show **902 lines** and **6,109,390.00**. This query compares totals. The daily table covers 30 days, which you can see in the running total query in [12.01](../../12_sql_analytics_and_deployment/01_databricks_sql/lesson.md).

A matching grand total does not prove that each day is right. Cell 04 checks the grain, and you can compare any single day with Silver.

The same build is saved as a project notebook: [03_build_gold.py](../../../projects/ecomsphere/notebooks/gold/03_build_gold.py). Keep your tables; later chapters query them.

<details>
<summary><b>Restart the lab</b></summary>

`CREATE OR REPLACE` rebuilds each table, so you can run every cell again. To remove the Gold tables, run this cell.

**Cell 08 · Drop the Gold tables**

```python
for table in ["sales", "daily_sales"]:
    spark.sql(f"DROP TABLE IF EXISTS workspace.ecomsphere_gold.{table}")
```

</details>

## Check your understanding

1. What does one row of `daily_sales` stand for?
2. Why does `sales` keep cancelled lines?
3. Which check shows that a join did not repeat rows?

## FAQ

<details>
<summary><b>Why a table and not a view?</b></summary>

A view runs the joins each time someone queries it. A table stores the result, which suits data that is read often and rebuilt on a schedule. Chapter 09 shows materialized views, which store the result and refresh it for you.

</details>

<details>
<summary><b>Why use DECIMAL for money?</b></summary>

`DOUBLE` stores approximate values, so long sums can differ by small amounts. `DECIMAL(12,2)` stores exact amounts with two decimal places.

</details>

## References

- [CREATE TABLE AS SELECT](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-table-using)
- [Medallion architecture](https://docs.databricks.com/aws/en/lakehouse/medallion)
- [Dimensional modeling on Databricks](https://docs.databricks.com/aws/en/transform/data-modeling)

---

**Next** · [07.01 — Incremental loading](../../07_incremental_processing_and_cdc/01_incremental_loading/lesson.md)
