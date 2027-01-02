# 12.02 — Silver tables and data quality

**Free Edition**

## Where did 30 order lines go?

Bronze holds **1,030** order lines. A filter returns **1,000**. Before using that result, CedarCart needs to explain every missing line.

**Silver** prepares rows for the report. We need one current row per customer, one row per product and one valid copy of each order line. A **quarantine table** keeps rejected rows with a reason in `dq_reason`. We count exact copies and older customer versions separately.

| Source | Bronze | Silver | Quarantine | Repeats or older versions |
|---|---:|---:|---:|---:|
| Customers | 105 | 100 | 2 | 3 |
| Products | 52 | 50 | 2 | 0 |
| **Order lines** | **1,030** | **1,000** | **20** | **10** |

## Follow the order lines through Spark

![Remove ten duplicate lines and quarantine twenty failures to reach 1,000 trusted lines. Five lines fail each of four rules.](assets/order-checks.svg)

## Why customers and products come first

To check an order, we need to know whether its customer and product exist. Build those two tables first.

```mermaid
flowchart TD
    C["Clean customers<br/>100 IDs"] --> O["Check each order line"]
    P["Clean products<br/>50 IDs"] --> O
    B["Bronze orders<br/>Remove exact repeats"] --> O
    O --> S["Pass · Silver orders"]
    O --> Q["Fail · Save the row and reason"]
    style S fill:#d6f1e9,stroke:#20776c,color:#12344b
    style Q fill:#fce3da,stroke:#b05a3a,color:#7d301a
```

Each order line needs a real date, a positive quantity and matching customer and product IDs. Each failed rule accounts for **5 lines**. You’ll compare a strict cast, a filter and a full rebuild that keeps the reasons.

## What you need

- The same Free Edition workspace and `cedarcart` catalog used in 12.01.
- The Bronze tables from [12.01](../01_architecture_and_bronze/lesson.md): `customers` with 105 rows, `products` with 52, and `orders` with 1,030. This is part of the CedarCart project, so run 12.01 first.
- A new notebook. For a cell marked SQL below, switch the cell language to **SQL**.

## Exercise

### Step 1 — Cast the columns directly

**Work in** · Notebook · **Cell 01**

Bronze keeps every value as a string, so Silver must give each column a type. The quick way is `CAST`. An order line is one product on one order, and each has a date in `order_ts`.

1. Run **Cell 01**. Expect an invalid date to stop the conversion of `order_ts`.

**Cell 01 · Cast the order date directly**

```sql
SELECT order_id, CAST(order_ts AS TIMESTAMP) AS order_ts
FROM cedarcart.cedarcart_bronze.orders;
```

**Expected** · the cell fails with a cast error that shows the value `2026-13-45 10:00:00`. One impossible date stops all 1,030 lines.

Databricks checks casts strictly. This setting is called **ANSI mode**.

### Step 2 — Skip the bad values

**Work in** · Notebook · **Cell 02**

`try_cast` returns an empty value (`NULL`) when a value can't be converted, so the query keeps running. You can then filter out the bad lines and remove repeats.

Try the filter. Can the count alone explain which 30 lines went missing?

1. Run **Cell 02 · Filter the bad lines and count**

```sql
SELECT COUNT(*) AS rows FROM (
  SELECT DISTINCT o.order_id, o.order_line, o.order_ts, o.customer_id, o.product_id, o.quantity, o.unit_price
  FROM cedarcart.cedarcart_bronze.orders o
  LEFT SEMI JOIN cedarcart.cedarcart_bronze.customers c ON o.customer_id = c.customer_id
  LEFT SEMI JOIN cedarcart.cedarcart_bronze.products p ON o.product_id = p.product_id
  WHERE try_cast(o.order_ts AS TIMESTAMP) IS NOT NULL
    AND try_cast(o.quantity AS INT) > 0
);
```

**Expected** · 1,000 rows. The query works, but 30 lines are gone and nothing records which ones or why.

A `LEFT SEMI JOIN` keeps a line only when a match exists, without adding columns.

### Step 3 — Build Silver customers

**Work in** · Notebook · **Cells 03–05**

Now keep a reason for every rejected row. First, clean the values and check the rules. Keep the latest valid version of each customer.

A valid row has no `dq_reason`. A failed check leaves a reason for the quarantine table.

| Raw row | Problem | What happens |
|---|---|---|
| `C001`, email with spaces and capitals | Extra spaces and mixed case | Trim the spaces and use lowercase |
| `C009`, country `"INDIA "` | Extra space and capitals | Fixed: `India` |
| `C021` twice: Pune (1 Nov) and Kochi (1 Oct) | Two versions | The Pune row is newer and wins |
| Empty `customer_id` | No key | Quarantine · `missing_customer_id` |
| `C901`, incomplete email | No `@` | Quarantine · `invalid_email` |

```mermaid
flowchart TD
    A["C009 · INDIA with a space"] -->|Trim and standardize| B["India"]
    C["C021 · Kochi in October<br/>Pune in November"] -->|Keep latest valid row| D["Pune"]
    E["Missing customer ID"] -->|Save the reason| F["Quarantine"]
    style F fill:#fce3da,stroke:#b05a3a,color:#7d301a
```

Spaces can be fixed. A missing ID needs a decision at the source. That’s why these rows take different paths.

1. Run **Cell 03 · Standardize and check customers**

```python
from pyspark.sql import functions as F
from pyspark.sql.window import Window

country = F.upper(F.trim("country"))

customers_checked = (spark.table("cedarcart.cedarcart_bronze.customers")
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
    .saveAsTable("cedarcart.cedarcart_silver.customers_quarantine"))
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
    .saveAsTable("cedarcart.cedarcart_silver.customers"))

print(spark.table("cedarcart.cedarcart_silver.customers").count(),
      spark.table("cedarcart.cedarcart_silver.customers_quarantine").count())
```

**Expected** · `100 2`. The 105 Bronze rows are 100 customers, 2 rejected rows, and 3 older versions.

### Step 4 — Build Silver products

**Work in** · Notebook · **Cell 06**

Standardize categories first. For example, `" ELECTRONICS"` becomes `Electronics`. Two product records still fail.

| Product | Failed check | `dq_reason` |
|---|---|---|
| `P901` | Price is −100.00 | `non_positive_price` |
| `P902` | Name is missing | `missing_product_name` |

1. Run **Cell 06 · Build Silver products**

```python
products_checked = (spark.table("cedarcart.cedarcart_bronze.products")
    .withColumn("category", F.initcap(F.trim("category")))
    .withColumn("dq_reason",
        F.when(F.col("product_name").isNull() | (F.trim("product_name") == ""), "missing_product_name")
         .when(F.expr("try_cast(unit_price AS DECIMAL(10,2)) <= 0"), "non_positive_price")))

(products_checked.where("dq_reason IS NOT NULL")
    .write.mode("overwrite")
    .saveAsTable("cedarcart.cedarcart_silver.products_quarantine"))

(products_checked.where("dq_reason IS NULL")
    .select("product_id", "product_name", "category",
            F.col("unit_price").cast("decimal(10,2)").alias("unit_price"),
            F.col("updated_at").cast("timestamp").alias("updated_at"))
    .write.mode("overwrite")
    .saveAsTable("cedarcart.cedarcart_silver.products"))

print(spark.table("cedarcart.cedarcart_silver.products").count(),
      spark.table("cedarcart.cedarcart_silver.products_quarantine").count())
```

**Expected** · `50 2`.

### Step 5 — Build Silver order lines

**Work in** · Notebook · **Cells 07–09**

An order line is identified by `order_id` and `order_line`. Order `O00281`, line 1, appears twice with identical values, so one copy is removed.

| Before the check | After the check |
|---|---|
| `O00281`, line 1, product `P024`, amount 4,780, twice | Keep one copy |
| `O00281`, lines 2 and 3, different products | Keep both lines |
| `O90011`, quantity zero | Keep the row in quarantine with its reason |

The code compares all eight order fields. It leaves out the file path and load time. Two rows with the same line number but different prices would need a separate rule to decide which version to keep.

The other rules reject a line. A reference check asks whether the customer or product exists in Silver. This is called **referential integrity**.

| Order line | Value that fails | `dq_reason` |
|---|---|---|
| `O90016` | `order_ts` = `2026-13-45 10:00:00` | `invalid_order_ts` |
| `O90011` | `quantity` = 0 | `non_positive_quantity` |
| `O90001` | `customer_id` = `C999` | `unknown_customer` |
| `O90006` | `product_id` = `P999` | `unknown_product` |

```mermaid
flowchart TD
    B["Valid date and positive quantity?"]
    B -->|Yes| C["Customer and product both found?"]
    B -->|No| Q["Quarantine with dq_reason"]
    C -->|No| Q
    C -->|Yes| S["Silver · ready for reporting"]
    style S fill:#d6f1e9,stroke:#20776c,color:#12344b
    style Q fill:#fce3da,stroke:#b05a3a,color:#7d301a
```

1. Run **Cell 07 · Remove duplicates and check the rules**

```python
business_columns = ["order_id", "order_line", "order_ts", "customer_id",
                    "product_id", "quantity", "unit_price", "status"]

known_customers = spark.table("cedarcart.cedarcart_silver.customers").select("customer_id", F.lit(True).alias("has_customer"))
known_products = spark.table("cedarcart.cedarcart_silver.products").select("product_id", F.lit(True).alias("has_product"))

orders_checked = (spark.table("cedarcart.cedarcart_bronze.orders")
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

Look at `O00007`, line 2. Its status in the file is `"CANCELLED "`, with an extra space. Cell 08 uses `trim` to remove the space and `lower` to make the text lowercase.

| Status in Bronze | Status in Silver | Why it matters |
|---|---|---|
| `"CANCELLED "` | `cancelled` | The revenue rule now catches this line |
| `"SHIPPED "` | `shipped` | Both spellings count as the same status |

That cancelled line has two items at 4,940 each. If we compared the original text with `cancelled`, we could count **9,880** as revenue by mistake.

**Cell 08 · Save Silver orders and quarantine**

```python
(orders_checked.where("dq_reason IS NOT NULL")
    .write.mode("overwrite")
    .saveAsTable("cedarcart.cedarcart_silver.orders_quarantine"))

(orders_checked.where("dq_reason IS NULL")
    .select("order_id",
            F.col("order_line").cast("int").alias("order_line"),
            F.col("order_ts").cast("timestamp").alias("order_ts"),
            "customer_id", "product_id",
            F.col("quantity").cast("int").alias("quantity"),
            F.col("unit_price").cast("decimal(10,2)").alias("unit_price"),
            F.lower(F.trim("status")).alias("status"))
    .write.mode("overwrite")
    .saveAsTable("cedarcart.cedarcart_silver.orders"))
```

3. Run **Cell 09**. It counts the rejected lines for each reason.

**Cell 09 · Count the rejected lines by reason**

```sql
SELECT dq_reason, COUNT(*) AS rows
FROM cedarcart.cedarcart_silver.orders_quarantine
GROUP BY dq_reason
ORDER BY dq_reason;
```

**Expected** · four reasons with 5 rows each, 20 in total.

### Step 6 — Reconcile every Bronze row

**Work in** · Notebook · **Cells 10 and 10A**

**Reconciliation** means proving that the rows going in equal the rows accounted for. First calculate the gap. Then count the repeated order lines directly to see if they explain it.

1. Run **Cell 10 · Reconcile Bronze with Silver and quarantine**

```python
rows = []
for source in ["customers", "products", "orders"]:
    bronze = spark.table(f"cedarcart.cedarcart_bronze.{source}").count()
    silver = spark.table(f"cedarcart.cedarcart_silver.{source}").count()
    quarantine = spark.table(f"cedarcart.cedarcart_silver.{source}_quarantine").count()
    rows.append((source, bronze, silver, quarantine, bronze - silver - quarantine))

display(spark.createDataFrame(rows, ["source", "bronze", "silver", "quarantine", "duplicates_or_older"]))
```

**Expected**

| source | bronze | silver | quarantine | duplicates_or_older |
|---|---:|---:|---:|---:|
| customers | 105 | 100 | 2 | 3 |
| products | 52 | 50 | 2 | 0 |
| orders | 1,030 | 1,000 | 20 | 10 |

Read each row across. **1,030 order lines = 1,000 accepted + 20 quarantined + 10 duplicates.** Across the three files, the row counts balance at 1,187 = 1,150 + 24 + 13. Only order lines enter the sales calculation.

### Count the repeats directly

If we lost a row by mistake, the subtraction in Cell 10 would treat it as another duplicate. Check the original rows separately. For each group of identical lines, keep one copy and count the rest. For example, two copies of `O00281` line 1 give **2 − 1 = 1** repeat.

**Cell 10A · Check the order lines against Bronze**

```python
bronze_orders = spark.table("cedarcart.cedarcart_bronze.orders")
groups = bronze_orders.groupBy(*business_columns).count()
repeats = groups.selectExpr("coalesce(sum(count - 1), 0) AS extra").first()["extra"]
accepted = spark.table("cedarcart.cedarcart_silver.orders").count()
rejected = spark.table("cedarcart.cedarcart_silver.orders_quarantine").count()
print(accepted, rejected, repeats)
if accepted + rejected + repeats != bronze_orders.count():
    raise ValueError("Some order lines are missing or counted twice")
```

**Expected** · `1000 20 10`. This time we counted all three groups separately. If the counts disagree, check for lost rows or extra matches in a join. Even when they agree, inspect the reasons in Step 5 to see whether the right rows went into quarantine.

You can also run the cleaning and count check in [02_build_silver.py](../../../projects/cedarcart/notebooks/silver/02_build_silver.py). Keep your tables. The Gold lesson reads them.

<details>
<summary><b>Restart the lab</b></summary>

Every write uses `overwrite`, so you can run **Cell 03** onwards again at any time. To remove the Silver tables, run this cell.

**Cell 11 · Drop the Silver tables**

```python
for table in ["customers", "products", "orders"]:
    spark.sql(f"DROP TABLE IF EXISTS cedarcart.cedarcart_silver.{table}")
    spark.sql(f"DROP TABLE IF EXISTS cedarcart.cedarcart_silver.{table}_quarantine")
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

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. What information did the filter in Step 2 lose?
2. Why are emails standardized before they are checked?
3. Which tables must exist before order lines can be checked?

</details>

<details>
<summary><b>Why rebuild Silver in full instead of adding only new rows?</b></summary>

A full rebuild is simple and safe for this data size: running it twice gives the same tables. For larger datasets, consider processing only changed rows.

</details>

<details>
<summary><b>How does a fixed row get out of quarantine?</b></summary>

Load a correction under a new file name. Silver checks it on the next run. The original bad row can still appear in quarantine because Bronze keeps the original file. Track which rejects have been resolved separately.

</details>

## References

- [try_cast](https://docs.databricks.com/aws/en/sql/language-manual/functions/try_cast)
- [ANSI mode](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-ansi-compliance)
- [Medallion architecture](https://docs.databricks.com/aws/en/lakehouse/medallion)

---

[Course map](../../../README.md) · **Next** · [12.03 — Gold, orchestration and reporting](../03_gold_and_data_modeling/lesson.md)
