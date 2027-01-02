# 05.03 — Data transformation

**Free Edition**

## What does a transformation do?

Data often arrives in a shape you can’t report on yet. A price might be stored as text, a quantity might be missing and the customer’s city might sit in another table.

A Spark **transformation** takes a **DataFrame**, which is a table of rows and columns, and describes a new one. Changing a column, filtering rows and joining two tables are all transformations.

| Term | Meaning | In this lesson |
|---|---|---|
| Cast | Change a value’s data type | Turn the text `"500"` into the number 500 |
| Derive | Calculate a new column | Quantity × price gives `amount` |
| Filter | Keep only the rows that meet a rule | Leave out cancelled orders |
| Join | Match rows from two tables on a shared value | Find each order’s city |
| Aggregate | Combine many rows into a summary | Total the revenue for each city |

## Why can a join lose rows?

An order holds a customer ID such as `C1`. The city is in the `customers` table. A **join** uses the ID to connect the two. The shared column is called the **key**.

Five orders come in and one is cancelled. The other four are worth **4,400** in total. One of them, `O5`, belongs to customer `C9`, who isn’t in the `customers` table.

![O4 matches a customer with no city. O5 has no customer match. The left join keeps O5 and accounts for the missing 700.](assets/join-rows.svg)

| If your report should include… | Use | Orders kept | Revenue |
|---|---|---:|---:|
| Only orders whose customer is in the table | Inner join | 3 | 3,700 |
| Every order, even if the customer or city is unknown | Left join | 4 | **4,400** |

The inner join drops `O5` and its **700** without an error.

A join can also repeat rows. If `C1` appeared twice in `customers`, each `C1` order would be counted twice. So each key should appear only once in that table.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data.

## Exercise

### Step 1 — Clean, cast, and derive

**Work in** · Notebook · **Cells 01–03**

The app sends every value as text. There are 5 orders, and `O3` is cancelled. One quantity is missing, and this example counts a missing quantity as 1.

Take order `O2`. Its quantity is empty, so it becomes **1**. Its price `"1500"` becomes a number. The amount is 1 × 1500 = **1500**.

1. Run **Cell 01 · Create orders and customers**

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

2. Run **Cell 02**. It changes the text to numbers, fills the missing quantity, tidies `status` and adds `amount`.

**Cell 02 · Clean and add the amount**

```python
clean = (orders
    .withColumn("quantity", F.coalesce(F.col("quantity").cast("int"), F.lit(1)))
    .withColumn("price", F.col("price").cast("int"))
    .withColumn("status", F.lower(F.trim("status")))
    .withColumn("amount", F.col("quantity") * F.col("price")))
display(clean)
```

Read `coalesce(quantity, 1)` as “use the quantity, or 1 if it’s empty.” `trim` removes extra spaces and `lower` makes the text lowercase.

**Expected:** `O1` has amount 1000, and `O2` has quantity 1 and amount 1500.

3. Run **Cell 03 · Filter and total**

```python
valid = clean.where(F.col("status") != "cancelled")
print(valid.count(), valid.agg(F.sum("amount")).first()[0])
```

**Expected:** `4 4400`. These are the four orders your report should account for.

### Step 2 — Inner join

**Work in** · Notebook · **Cell 04**

An **inner join** keeps an order only when its customer ID is found in `customers`. What will happen to order `O5`, worth 700?

1. Run **Cell 04 · Total by city with an inner join**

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

### Step 3 — Keep every order

**Work in** · Notebook · **Cells 05–06**

A **left join** keeps every row from the left side, which is `valid` here. Where there’s no match, the customer’s columns are left empty, shown as `NULL`. The code then writes `Unknown` in place of an empty city.

1. Run **Cell 05 · Total by city with a left join**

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

2. Run **Cell 06 · Find unmatched orders**

```python
display(valid.join(customers, "customer_id", "left_anti"))
```

**Expected:** 1 row, `O5`. A `left_anti` join shows the left rows that have no match. Use it to find the orders you need to follow up.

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

A group returns one row for each key. A **window** keeps every row and adds a value computed over related rows, such as each order's rank within its city.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. Why was the inner-join total 700 short?
2. What does `coalesce` do in Cell 02?
3. Which join finds rows that have no match?

</details>

<details>
<summary><b>Why is amount NULL in some of my rows?</b></summary>

Arithmetic with `NULL` gives `NULL`. Fill or filter missing values before you calculate.

</details>

## References

- [Joins](https://docs.databricks.com/aws/en/transform/join)
- [PySpark functions](https://docs.databricks.com/aws/en/pyspark/reference/functions/)

---

[Course map](../../../README.md) · **Next** · [06.01 — Incremental loading](../../06_incremental_processing_and_cdc/01_incremental_loading/lesson.md)
