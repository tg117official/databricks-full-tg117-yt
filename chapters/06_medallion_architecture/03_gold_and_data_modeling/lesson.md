# 06.03 — Gold layer and data modeling

**Free Edition**

## Two reports, two revenue numbers

One analyst reports revenue of 6,800,990.00 and another reports 6,109,390.00 from the same Silver data. The gap of 691,600.00 is the value of cancelled orders: one query counted them and one did not. How do you publish one revenue figure that matches Silver?

| Report | Rule it used | Revenue |
|---|---|---:|
| First analyst | Every order line | 6,800,990.00 |
| Second analyst | Cancelled lines left out | 6,109,390.00 |

## The big picture

**Gold** holds tables shaped for business questions, with each business rule applied once. You build a detail table and a summary on top of it. The **grain** of a table says what one row stands for.

```mermaid
flowchart LR
    O["Silver orders"] --> S["Gold sales"]
    C["Silver customers"] --> S
    P["Silver products"] --> S
    S --> D["Gold daily_sales"]
```

| Data | One row represents | Why it exists |
|---|---|---|
| Silver `orders` | One valid order line | Trusted input |
| Gold `sales` | One order line with customer and product details | One place for joins and the revenue rule |
| Gold `daily_sales` | One day | Fast answer for trends and dashboards |

| Term | Meaning |
|---|---|
| **Fact** | A table of events, such as order lines |
| **Dimension** | A table that describes them, such as customers |
| **Star schema** | A fact table joined to its dimensions |
| **One big table (OBT)** | Fact and dimension columns already joined |

This lesson builds an OBT, `sales`, and a summary, `daily_sales`. It doesn't build a star schema. `sales` has 1,000 lines. Revenue counts 902 of them, because the other 98 are cancelled.

## What you need

- A Databricks Free Edition workspace.
- The Silver tables from [06.02](../02_silver_and_data_quality/lesson.md): 100 customers, 50 products, and 1,000 order lines. Run 06.01 and 06.02 first.
- A new notebook. For a cell marked SQL below, switch the cell language to **SQL**.

---

## Exercise

### Step 1 — Approach 1: let each report join Silver

**Work in** · Notebook · **Cells 01–02**

Revenue for one line is `quantity * unit_price`. Order `O00001` has three lines: 1 × 3340.00, 3 × 2630.00, and 4 × 1120.00. Its revenue is 3340.00 + 7890.00 + 4480.00 = 15710.00.

Both queries below look reasonable. Compare their totals.

1. Run **Cell 01**. It adds up every line.

**Cell 01 · Revenue from all lines**

```sql
SELECT SUM(quantity * unit_price) AS revenue
FROM workspace.ecomsphere_silver.orders;
```

**Expected:** 6,800,990.00.

2. Run **Cell 02**. It leaves out cancelled lines.

**Cell 02 · Revenue without cancelled lines**

```sql
SELECT SUM(quantity * unit_price) AS revenue
FROM workspace.ecomsphere_silver.orders
WHERE status <> 'cancelled';
```

**Expected:** 6,109,390.00. The business rule is that a cancelled order is not revenue, so this is the number to publish.

### Step 2 — Approach 2: build one sales table

**Work in** · Notebook · **Cells 03–04**

The fix is to write the joins and the revenue rule once. `sales` keeps all 1,000 lines, including cancelled ones, and adds a `revenue` column that is 0 for a cancelled line.

Predict: will the joins change the number of rows?

1. Run **Cell 03**. It joins order lines to customers and products.

**Cell 03 · Create the sales table**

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

2. Run **Cell 04**. It checks the grain of the new table.

**Cell 04 · Check one row per order line**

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

1. Run **Cell 05**. It groups the sold lines by day.

**Cell 05 · Create the daily sales table**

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

2. Run **Cell 06**. It shows the first two days.

**Cell 06 · Show the first two days**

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

1. Run **Cell 07**. It puts the three totals side by side.

**Cell 07 · Compare Silver with Gold**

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

**Expected:** all three show 902 lines and 6,109,390.00, over 30 days.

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

## Go deeper

<details>
<summary><b>Star schema or one big table</b></summary>

A **fact** table records events, such as order lines. A **dimension** table describes them, such as customers and products. A fact with its dimensions around it is a **star schema**.

```mermaid
flowchart TD
    D1["dim_customer"] --- F["fact_sales"]
    D2["dim_product"] --- F
    D3["dim_date"] --- F
```

| | Star schema | One big table (OBT), like `sales` |
|---|---|---|
| A query needs | Joins | No joins |
| A customer moves city | Change one dimension row | Rebuild or update many rows |
| Good for | Many subject areas that share dimensions | One area with simple consumers |

Larger platforms often keep a star schema as the model and build wide tables from it.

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
