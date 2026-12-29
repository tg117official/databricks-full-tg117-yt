# 05.03 — Data transformation

**Free Edition**

## Revenue per city is 700 short

A city report adds up to 3,700, but the orders add up to 4,400. One order belongs to a customer who is not in the customer table, and the join silently dropped it. How do you clean, combine, and total data without losing rows?

| Total | Amount |
|---|---:|
| All orders that were not cancelled | 4,400 |
| Total of the city report | 3,700 |

## The big picture

A **transformation** makes a new DataFrame from an old one. You filter rows, change types, add columns, fill missing values, join tables, and aggregate.

```mermaid
flowchart LR
    O["orders"] --> C["Clean and cast"] --> F["Filter"] --> J["Join customers"] --> A["Total by city"]
```

| Data | One row represents | Why it exists |
|---|---|---|
| `orders` | One order, as text | Input |
| `customers` | One customer | Adds the city |
| City report | One city | Output |

Before a join, check two things: what one row stands for, and whether the key is unique on the other side. A repeated key multiplies rows.

A left join keeps unmatched orders, but it doesn't make them correct. The business decides whether they count, or wait until the customer is known.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data.

---

## Exercise

### Step 1 — Clean, cast, and derive

**Work in** · Notebook · **Cells 01–03**

The app sends every value as text. There are 5 orders, and `O3` is cancelled. One quantity is missing, and EcomSphere treats a missing quantity as 1.

1. Run **Cell 01**. It creates both DataFrames.

**Cell 01 · Create orders and customers**

```python
from pyspark.sql import functions as F

orders = spark.createDataFrame(
    [("O1", "C1", "2", "500", "completed"), ("O2", "C2", None, "1500", " Completed"),
     ("O3", "C1", "1", "900", "cancelled"), ("O4", "C3", "3", "400", "shipped"),
     ("O5", "C9", "1", "700", "completed")],
    "order_id STRING, customer_id STRING, quantity STRING, price STRING, status STRING")

customers = spark.createDataFrame(
    [("C1", "Pune"), ("C2", "Delhi"), ("C3", None)],
    "customer_id STRING, city STRING")
```

2. Run **Cell 02**. It casts the types, fills the missing quantity, and adds `amount`.

**Cell 02 · Clean and add the amount**

```python
clean = (orders
    .withColumn("quantity", F.coalesce(F.col("quantity").cast("int"), F.lit(1)))
    .withColumn("price", F.col("price").cast("int"))
    .withColumn("status", F.lower(F.trim("status")))
    .withColumn("amount", F.col("quantity") * F.col("price")))
display(clean)
```

**Expected:** `O1` has amount 1000, and `O2` has quantity 1 and amount 1500.

3. Run **Cell 03**. It removes cancelled orders and totals the rest.

**Cell 03 · Filter and total**

```python
valid = clean.where(F.col("status") != "cancelled")
print(valid.count(), valid.agg(F.sum("amount")).first()[0])
```

**Expected:** `4 4400`.

### Step 2 — Approach 1: inner join

**Work in** · Notebook · **Cell 04**

A **join** combines rows that share a key. `C9` is not in `customers`. Predict what an inner join does with order `O5`, worth 700.

1. Run **Cell 04**. It joins and totals by city.

**Cell 04 · Total by city with an inner join**

```python
report = (valid.join(customers, "customer_id", "inner")
    .groupBy("city")
    .agg(F.count("*").alias("orders"), F.sum("amount").alias("revenue")))
display(report)
print(report.agg(F.sum("revenue")).first()[0])
```

**Expected:** a total of 3700. `O5` disappeared without an error.

| Order | Customer | Found in `customers`? | In the inner join? |
|---|---|---|---|
| `O1` | `C1` | Yes | Yes |
| `O5` | `C9` | No | No |

### Step 3 — Approach 2: keep every order

**Work in** · Notebook · **Cells 05–06**

A **left join** keeps every row of the left side, and puts `NULL` where no match exists. You give both kinds of missing city a clear name.

1. Run **Cell 05**. It builds the report with a left join.

**Cell 05 · Total by city with a left join**

```python
report = (valid.join(customers, "customer_id", "left")
    .fillna("Unknown", subset=["city"])
    .groupBy("city")
    .agg(F.count("*").alias("orders"), F.sum("amount").alias("revenue"))
    .orderBy("city"))
display(report)
print(report.agg(F.sum("revenue")).first()[0])
```

**Expected:**

| city | orders | revenue |
|---|---:|---:|
| Delhi | 1 | 1,500 |
| Pune | 1 | 1,000 |
| Unknown | 2 | 1,900 |

The total is 4400. `Unknown` holds `O4`, whose customer has no city, and `O5`, whose customer is missing.

2. Run **Cell 06**. It lists the orders with no matching customer.

**Cell 06 · Find unmatched orders**

```python
display(valid.join(customers, "customer_id", "left_anti"))
```

**Expected:** 1 row, `O5`. A `left_anti` join returns left rows that have no match.

> [!IMPORTANT]
> A join can also add rows. If `customers` held `C1` twice, each `C1` order would appear twice and revenue would rise. Check that the key is unique before you join.

<details>
<summary><b>Restart the lab</b></summary>

This lab creates no tables. Run **Cell 01** again to start over.

</details>

## Go deeper

<details>
<summary><b>The same logic in SQL</b></summary>

```text
SELECT COALESCE(c.city, 'Unknown') AS city, COUNT(*) AS orders, SUM(o.quantity * o.price) AS revenue
FROM clean_orders o
LEFT JOIN customers c ON o.customer_id = c.customer_id
WHERE o.status <> 'cancelled'
GROUP BY 1;
```

</details>

<details>
<summary><b>Window functions</b></summary>

A group returns one row for each key. A **window** keeps every row and adds a value computed over related rows, such as each order's rank within its city. Chapter 06 uses one to keep the newest version of a customer.

</details>

## Check your understanding

1. Why was the inner-join total 700 short?
2. What does `coalesce` do in Cell 02?
3. Which join finds rows that have no match?

## FAQ

<details>
<summary><b>Why is amount NULL in some of my rows?</b></summary>

Arithmetic with `NULL` gives `NULL`. Fill or filter missing values before you calculate.

</details>

## References

- [Joins](https://docs.databricks.com/aws/en/transform/join)
- [PySpark functions](https://docs.databricks.com/aws/en/pyspark/reference/functions/)
