# 06.02 — Silver layer and data quality

**Free Edition**

## 30 rows that must not reach a report

Bronze holds 1,030 order lines, but only 1,000 are real sales lines. 10 are exact repeats, and 20 have a bad date, quantity, customer, or product. How do you keep the 1,000 good lines and still account for all 1,030?

| Problem in Bronze orders | Lines |
|---|---:|
| Exact duplicates | 10 |
| A date that does not exist | 5 |
| Quantity of 0 or less | 5 |
| Customer that does not exist | 5 |
| Product that does not exist | 5 |

## The big picture

**Silver** holds rows you can trust: correct types, one row per key, and valid references. **Quarantine** is a table that keeps each rejected row with the reason it failed, so nothing disappears.

```mermaid
flowchart LR
    B["Bronze rows"] --> S["Standardize and remove duplicates"] --> R{"Passes every rule?"}
    R -->|yes| T["Silver table"]
    R -->|no| Q["Quarantine table with dq_reason"]
```

| Data | One row represents | Why it exists |
|---|---|---|
| Bronze `orders` | One line as the file sent it | Trace and replay |
| Silver `orders` | One valid order line | Reports are built from it |
| `orders_quarantine` | One rejected order line | Someone can investigate and fix it |

You build one source at a time, then check that every Bronze row is accounted for.

| Check | Question |
|---|---|
| Completeness | Is a required value missing? |
| Type | Is the date a real date, and the number a number? |
| Standard form | Are spaces and letter case the same everywhere? |
| Duplicates | Is this a repeat or an older version of a row? |
| References | Does the customer and product exist? |
| Business rules | Is the quantity above zero? |

A repeat or an older version is removed. A row that breaks a rule goes to quarantine.

## What you need

- A Databricks Free Edition workspace.
- The Bronze tables from [06.01](../01_architecture_and_bronze/lesson.md): `customers` with 105 rows, `products` with 52, and `orders` with 1,030. This is part of the EcomSphere project, so run 06.01 first.
- A new notebook. For a cell marked SQL below, switch the cell language to **SQL**.

---

## Exercise

### Step 1 — Approach 1: cast the columns directly

**Work in** · Notebook · **Cell 01**

Bronze keeps every value as a string, so Silver must give each column a type. The quick way is `CAST`. An order line is one product on one order, and each has a date in `order_ts`.

1. Run **Cell 01**. It converts `order_ts` to a timestamp.

**Cell 01 · Cast the order date directly**

```sql
SELECT order_id, CAST(order_ts AS TIMESTAMP) AS order_ts
FROM workspace.ecomsphere_bronze.orders;
```

**Expected:** the cell fails with a cast error that shows the value `2026-13-45 10:00:00`. One impossible date stops all 1,030 lines.

Databricks checks casts strictly. This setting is called **ANSI mode**.

### Step 2 — Approach 2: skip the bad values

**Work in** · Notebook · **Cell 02**

`try_cast` returns an empty value (`NULL`) when a value can't be converted, so the query keeps running. You can then filter out the bad lines and remove repeats.

Predict first: how many of the 1,030 lines will be left?

1. Run **Cell 02**. It filters and counts the order lines.

**Cell 02 · Filter the bad lines and count**

```sql
SELECT COUNT(*) AS rows FROM (
  SELECT DISTINCT o.order_id, o.order_line, o.order_ts, o.customer_id, o.product_id, o.quantity, o.unit_price
  FROM workspace.ecomsphere_bronze.orders o
  LEFT SEMI JOIN workspace.ecomsphere_bronze.customers c ON o.customer_id = c.customer_id
  LEFT SEMI JOIN workspace.ecomsphere_bronze.products p ON o.product_id = p.product_id
  WHERE try_cast(o.order_ts AS TIMESTAMP) IS NOT NULL
    AND try_cast(o.quantity AS INT) > 0
);
```

**Expected:** 1,000 rows. The query works, but 30 lines are gone and nothing records which ones or why.

A `LEFT SEMI JOIN` keeps a line only when a match exists, without adding columns.

### Step 3 — Build Silver customers

**Work in** · Notebook · **Cells 03–05**

Approach 3 does four things in order: standardize, check rules, set bad rows aside, keep one row per key. Customers come first, because orders are checked against them.

| Raw row | Problem | What happens |
|---|---|---|
| `C001`, `"  MEERA.KHAN1@EXAMPLE.COM "` | Spaces and capitals | Fixed: `meera.khan1@example.com` |
| `C009`, country `"INDIA "` | Spelling | Fixed: `India` |
| `C021` twice: Pune (1 Nov) and Kochi (1 Oct) | Two versions | The Pune row is newer and wins |
| Empty `customer_id` | No key | Quarantine |
| `C901`, `test.record.example.com` | No `@` | Quarantine |

Standardize first, so that a fixable value is not rejected.

1. Run **Cell 03**. It standardizes the values and gives each row a `dq_reason`, which stays empty for a good row.

**Cell 03 · Standardize and check customers**

```python
from pyspark.sql import functions as F
from pyspark.sql.window import Window

country = F.upper(F.trim("country"))

customers_checked = (spark.table("workspace.ecomsphere_bronze.customers")
    .withColumn("email", F.lower(F.trim("email")))
    .withColumn("country", F.when(country.isin("IN", "INDIA"), "India").otherwise(F.trim("country")))
    .withColumn("dq_reason",
        F.when(F.col("customer_id").isNull(), "missing_customer_id")
         .when(F.col("email").isNull() | ~F.col("email").contains("@"), "invalid_email")))
```

2. Run **Cell 04**. It writes the rejected rows to quarantine.

**Cell 04 · Save rejected customers**

```python
(customers_checked.where("dq_reason IS NOT NULL")
    .write.mode("overwrite")
    .saveAsTable("workspace.ecomsphere_silver.customers_quarantine"))
```

3. Run **Cell 05**. It keeps the newest row for each customer and writes the Silver table.

**Cell 05 · Keep the latest row per customer**

```python
latest = Window.partitionBy("customer_id").orderBy(F.col("updated_at").desc())

(customers_checked.where("dq_reason IS NULL")
    .withColumn("row_number", F.row_number().over(latest))
    .where("row_number = 1")
    .select("customer_id", "first_name", "last_name", "email", "city", "country",
            F.col("updated_at").cast("timestamp").alias("updated_at"))
    .write.mode("overwrite")
    .saveAsTable("workspace.ecomsphere_silver.customers"))

print(spark.table("workspace.ecomsphere_silver.customers").count(),
      spark.table("workspace.ecomsphere_silver.customers_quarantine").count())
```

**Expected:** `100 2`. The 105 Bronze rows are 100 customers, 2 rejected rows, and 3 older versions.

### Step 4 — Build Silver products

**Work in** · Notebook · **Cell 06**

Products follow the same pattern. Category values such as `" ELECTRONICS"` need trimming and one spelling. `P901` has a price of -100.00 and `P902` has no name.

1. Run **Cell 06**. It checks, splits, and saves the 52 product rows.

**Cell 06 · Build Silver products**

```python
products_checked = (spark.table("workspace.ecomsphere_bronze.products")
    .withColumn("category", F.initcap(F.trim("category")))
    .withColumn("dq_reason",
        F.when(F.col("product_name").isNull() | (F.trim("product_name") == ""), "missing_product_name")
         .when(F.expr("try_cast(unit_price AS DECIMAL(10,2)) <= 0"), "non_positive_price")))

(products_checked.where("dq_reason IS NOT NULL")
    .write.mode("overwrite")
    .saveAsTable("workspace.ecomsphere_silver.products_quarantine"))

(products_checked.where("dq_reason IS NULL")
    .select("product_id", "product_name", "category",
            F.col("unit_price").cast("decimal(10,2)").alias("unit_price"),
            F.col("updated_at").cast("timestamp").alias("updated_at"))
    .write.mode("overwrite")
    .saveAsTable("workspace.ecomsphere_silver.products"))

print(spark.table("workspace.ecomsphere_silver.products").count(),
      spark.table("workspace.ecomsphere_silver.products_quarantine").count())
```

**Expected:** `50 2`.

### Step 5 — Build Silver order lines

**Work in** · Notebook · **Cells 07–09**

An order line is identified by `order_id` and `order_line`. Order `O00281`, line 1, appears twice with identical values, so one copy is removed.

The other rules reject a line. A reference check asks whether the customer or product exists in Silver. This is called **referential integrity**.

| Order line | Value that fails | `dq_reason` |
|---|---|---|
| `O90016` | `order_ts` = `2026-13-45 10:00:00` | `invalid_order_ts` |
| `O90011` | `quantity` = 0 | `non_positive_quantity` |
| `O90001` | `customer_id` = `C999` | `unknown_customer` |
| `O90006` | `product_id` = `P999` | `unknown_product` |

1. Run **Cell 07**. It removes exact repeats and marks each line that fails a rule.

**Cell 07 · Remove duplicates and check the rules**

```python
business_columns = ["order_id", "order_line", "order_ts", "customer_id",
                    "product_id", "quantity", "unit_price", "status"]

known_customers = spark.table("workspace.ecomsphere_silver.customers").select("customer_id", F.lit(True).alias("has_customer"))
known_products = spark.table("workspace.ecomsphere_silver.products").select("product_id", F.lit(True).alias("has_product"))

orders_checked = (spark.table("workspace.ecomsphere_bronze.orders")
    .dropDuplicates(business_columns)
    .join(known_customers, "customer_id", "left")
    .join(known_products, "product_id", "left")
    .withColumn("dq_reason",
        F.when(F.expr("try_cast(order_ts AS TIMESTAMP)").isNull(), "invalid_order_ts")
         .when(F.expr("coalesce(try_cast(quantity AS INT), 0) <= 0"), "non_positive_quantity")
         .when(F.col("has_customer").isNull(), "unknown_customer")
         .when(F.col("has_product").isNull(), "unknown_product"))
    .drop("has_customer", "has_product"))
```

2. Run **Cell 08**. It saves the rejected lines and the good lines.

**Cell 08 · Save Silver orders and quarantine**

```python
(orders_checked.where("dq_reason IS NOT NULL")
    .write.mode("overwrite")
    .saveAsTable("workspace.ecomsphere_silver.orders_quarantine"))

(orders_checked.where("dq_reason IS NULL")
    .select("order_id",
            F.col("order_line").cast("int").alias("order_line"),
            F.col("order_ts").cast("timestamp").alias("order_ts"),
            "customer_id", "product_id",
            F.col("quantity").cast("int").alias("quantity"),
            F.col("unit_price").cast("decimal(10,2)").alias("unit_price"),
            F.lower(F.trim("status")).alias("status"))
    .write.mode("overwrite")
    .saveAsTable("workspace.ecomsphere_silver.orders"))
```

3. Run **Cell 09**. It counts the rejected lines for each reason.

**Cell 09 · Count the rejected lines by reason**

```sql
SELECT dq_reason, COUNT(*) AS rows
FROM workspace.ecomsphere_silver.orders_quarantine
GROUP BY dq_reason
ORDER BY dq_reason;
```

**Expected:** four reasons with 5 rows each, 20 in total.

### Step 6 — Reconcile every Bronze row

**Work in** · Notebook · **Cell 10**

**Reconciliation** means proving that the rows going in equal the rows accounted for. Removed duplicates and older versions are whatever is neither in Silver nor in quarantine.

1. Run **Cell 10**. It shows one line for each source.

**Cell 10 · Reconcile Bronze with Silver and quarantine**

```python
rows = []
for source in ["customers", "products", "orders"]:
    bronze = spark.table(f"workspace.ecomsphere_bronze.{source}").count()
    silver = spark.table(f"workspace.ecomsphere_silver.{source}").count()
    quarantine = spark.table(f"workspace.ecomsphere_silver.{source}_quarantine").count()
    rows.append((source, bronze, silver, quarantine, bronze - silver - quarantine))

display(spark.createDataFrame(rows, ["source", "bronze", "silver", "quarantine", "duplicates_or_older"]))
```

**Expected:**

| source | bronze | silver | quarantine | duplicates_or_older |
|---|---:|---:|---:|---:|
| customers | 105 | 100 | 2 | 3 |
| products | 52 | 50 | 2 | 0 |
| orders | 1,030 | 1,000 | 20 | 10 |

In total, 1,187 = 1,150 + 24 + 13.

> [!NOTE]
> This table proves that the counts add up. It does not prove that the right rows were rejected; the reasons in Step 5 and the rule tests do that.

The same cleaning is saved as a project notebook: [02_build_silver.py](../../../projects/ecomsphere/notebooks/silver/02_build_silver.py). Keep your tables; the Gold lesson reads them.

<details>
<summary><b>Restart the lab</b></summary>

Every write uses `overwrite`, so you can run **Cell 03** onwards again at any time. To remove the Silver tables, run this cell.

**Cell 11 · Drop the Silver tables**

```python
for table in ["customers", "products", "orders"]:
    spark.sql(f"DROP TABLE IF EXISTS workspace.ecomsphere_silver.{table}")
    spark.sql(f"DROP TABLE IF EXISTS workspace.ecomsphere_silver.{table}_quarantine")
```

</details>

## Go deeper

<details>
<summary><b>What happens when a row breaks two rules</b></summary>

`when` stops at the first rule that matches, so each row gets one reason. If you need every failed rule, build a list of reasons with `concat_ws` and reject the row when the list is not empty.

</details>

<details>
<summary><b>Rules that warn instead of reject</b></summary>

Not every unusual value is an error. A very large quantity may be real. Keep such a row in Silver and add a warning column, and keep quarantine for rows that would make a report wrong.

</details>

## Check your understanding

1. Why does Approach 2 give a correct count and still fail as a design?
2. Why are emails standardized before they are checked?
3. Which tables must exist before order lines can be checked?

## FAQ

<details>
<summary><b>Why rebuild Silver in full instead of adding only new rows?</b></summary>

A full rebuild is simple and safe for this data size: running it twice gives the same tables. Chapter 07 processes only new and changed rows.

</details>

<details>
<summary><b>How does a fixed row get out of quarantine?</b></summary>

The source sends a corrected file, Bronze loads it, and the next Silver run checks it again. Nobody edits the quarantine table by hand.

</details>

## References

- [try_cast](https://docs.databricks.com/aws/en/sql/language-manual/functions/try_cast)
- [ANSI mode](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-ansi-compliance)
- [Medallion architecture](https://docs.databricks.com/aws/en/lakehouse/medallion)
