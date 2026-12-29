# 12.01 — Databricks SQL

**Free Edition**

## Every analyst writes a different revenue query

Three analysts answer "sales by category" with three queries, and one of them includes cancelled orders, so their total is 6,800,990.00 instead of 6,109,390.00. How do you give everyone one governed answer?

| Query | Total revenue |
|---|---:|
| Uses Gold `revenue` | 6,109,390.00 |
| Multiplies every line | 6,800,990.00 |

## The big picture

**Databricks SQL** is the SQL side of the platform. A **SQL warehouse** is the compute that runs the queries, and the **SQL editor** is where you write them. A **view** saves a query under a name that others can use.

```mermaid
flowchart LR
    G["Gold sales"] --> V["View: category_sales"] --> U["Analysts, dashboards, BI tools"]
    W["SQL warehouse"] --- V
```

| Layer | What it is |
|---|---|
| **Table** | Data in cloud storage |
| **SQL warehouse** | Compute that runs queries: serverless, pro, or classic |
| **Query** | The SQL you write in the editor |
| **Dashboard** (12.02) | Visuals built on queries |

## What you need

- A Databricks Free Edition workspace. It has one small SQL warehouse.
- The Gold tables `sales` and `daily_sales` from [06.03](../../06_medallion_architecture/03_gold_and_data_modeling/lesson.md). Run Chapter 06 first.

---

## Exercise

### Step 1 — Open the editor

**Work in** · SQL editor

1. In the left sidebar, click **SQL Editor**.
2. In the compute selector at the top, choose the SQL warehouse.
3. Run **Cell 01**. It counts the Gold sales lines.

**Cell 01 · Check the data**

```sql
SELECT COUNT(*) AS order_lines, SUM(revenue) AS revenue
FROM workspace.ecomsphere_gold.sales;
```

**Expected:** 1,000 order lines and 6,109,390.00. The warehouse may take a moment to start.

### Step 2 — Answer business questions

**Work in** · SQL editor · **Cells 02–04**

1. Run **Cell 02**. It totals revenue by category.

**Cell 02 · Revenue by category**

```sql
SELECT category, SUM(revenue) AS revenue
FROM workspace.ecomsphere_gold.sales
GROUP BY category
ORDER BY revenue DESC;
```

**Expected:** 5 categories, led by Electronics with 1,444,570.00 and ending with Fashion with 891,880.00.

2. Run **Cell 03**. It shows each day's share of the running total.

**Cell 03 · Running total by day**

```sql
SELECT order_date, revenue,
       SUM(revenue) OVER (ORDER BY order_date) AS running_revenue
FROM workspace.ecomsphere_gold.daily_sales
ORDER BY order_date;
```

**Expected:** 30 rows. The last `running_revenue` is 6,109,390.00.

3. Run **Cell 04**. It finds the top 3 products in each category.

**Cell 04 · Top products in each category**

```sql
WITH product_revenue AS (
  SELECT category, product_name, SUM(revenue) AS revenue
  FROM workspace.ecomsphere_gold.sales
  GROUP BY category, product_name
)
SELECT * FROM product_revenue
QUALIFY ROW_NUMBER() OVER (PARTITION BY category ORDER BY revenue DESC) <= 3
ORDER BY category, revenue DESC;
```

**Expected:** 15 rows, 3 for each category.

### Step 3 — Publish one definition

**Work in** · SQL editor · **Cells 05–06**

1. Run **Cell 05**. It creates the view.

**Cell 05 · Create the category view**

```sql
CREATE OR REPLACE VIEW workspace.ecomsphere_gold.category_sales
COMMENT 'Revenue by category, cancelled orders excluded' AS
SELECT category,
       COUNT(DISTINCT order_id) AS orders,
       SUM(quantity) AS units,
       SUM(revenue) AS revenue
FROM workspace.ecomsphere_gold.sales
WHERE status <> 'cancelled'
GROUP BY category;
```

2. Run **Cell 06**. It checks the view total.

**Cell 06 · Check the view**

```sql
SELECT COUNT(*) AS categories, SUM(revenue) AS revenue
FROM workspace.ecomsphere_gold.category_sales;
```

**Expected:** 5 categories and 6,109,390.00.

3. Click **Save** at the top of the editor, and name the query `ecomsphere_category_sales`.

**Expected:** the saved query appears in your workspace and can be shared.

The project queries are saved in [analytics_queries.sql](../../../projects/ecomsphere/analytics/analytics_queries.sql). Keep the view; the dashboard lesson can use it.

<details>
<summary><b>Restart the lab</b></summary>

**Cell 07 · Drop the view**

```sql
DROP VIEW IF EXISTS workspace.ecomsphere_gold.category_sales;
```

Then start again at Step 3.

</details>

## Go deeper

<details>
<summary><b>Warehouse types and size</b></summary>

SQL warehouses come as serverless, pro, and classic types. A larger size helps one heavy query. More clusters help many users at once. Auto-stop saves cost when nobody is querying.

</details>

<details>
<summary><b>Connect a BI tool</b></summary>

Tools such as Power BI and Tableau connect to a warehouse with its server name and HTTP path, shown under the warehouse's connection details. Users see only the data their privileges allow.

</details>

## Check your understanding

1. What runs a query in the SQL editor?
2. How does a view keep analysts consistent?
3. What does `QUALIFY` filter?

## FAQ

<details>
<summary><b>Can notebooks use a SQL warehouse?</b></summary>

Yes, for SQL cells. Python cells need notebook compute.

</details>

## References

- [Databricks SQL](https://docs.databricks.com/aws/en/sql/)
- [SQL warehouses](https://docs.databricks.com/aws/en/compute/sql-warehouse/)
- [Views](https://docs.databricks.com/aws/en/views/)
