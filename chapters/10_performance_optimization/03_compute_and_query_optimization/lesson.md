# 10.03 — Compute and query optimization

**Free Edition**

## How Databricks runs a query

You ask for the total sales of each product. Databricks has to decide which columns to read, how to match each order to a product and where to add the amounts. These choices affect how much work the query does.

A **query plan** shows the steps Spark chooses. A **query profile** shows what happened when the query ran.

```mermaid
flowchart TD
    B["Logical plan<br/>Join orders and products, then sum"]
    B --> C["Optimizer<br/>Can we read fewer columns?"]
    C --> D["Physical plan<br/>Choose how to join and add"]
    D -->|Run| F["Query profile<br/>Check rows, time and data moved"]
    style D fill:#e2edfa,stroke:#37648a,color:#12344b
    style F fill:#d6f1e9,stroke:#20776c,color:#12344b
```

Use `EXPLAIN` in SQL or `.explain()` in PySpark to inspect a plan. You can see the chosen operations before you ask for the result.

## Two ways to match the same rows

A **worker** does part of the calculation. Imagine a million orders spread across workers and a list of only ten products. Each order needs the matching product name.

### Sort-merge join

A **shuffle** moves rows between workers so matching keys meet. In this example Spark groups both sides by product ID and sorts the keys before matching them.

```mermaid
flowchart TD
    A["Orders · IDs 1 and 2"] -->|ID 1| W["Worker A · ID 1"]
    A -->|ID 2| X["Worker B · ID 2"]
    B["Products · IDs 1 and 2"] -->|Product 1| W
    B -->|Product 2| X
    style W fill:#e2edfa,stroke:#37648a,color:#12344b
    style X fill:#ddf3ef,stroke:#19736a,color:#12344b
```

### Broadcast hash join

**Broadcast** means sending a copy of the small product list to each worker. Each worker looks up a product by ID for the orders it already holds. The list must fit comfortably in memory.

```mermaid
flowchart TD
    P["Copy ten products"] --> A["Worker A<br/>Local orders + product list"]
    P --> B["Worker B<br/>Local orders + product list"]
    A --> C["Combine totals by product"]
    B --> C
    style P fill:#ffedc2,stroke:#9b6818,color:#563800
```

The join can now leave the orders in place. Adding the results by product can still move data.

**Adaptive Query Execution (AQE)** can change the plan as Spark learns how much data each step actually produced. **Photon** is the Databricks engine that processes batches of column values for supported operations. It runs on serverless compute and SQL warehouses.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data.

The Spark UI is not available on serverless compute, so this lesson uses the query plan and query profile.

Create `lab_1003` in Catalog Explorer before running the first cell. Reserve `tg117_1003` inside it for this exercise.

<details>
<summary><b>Create the lab_1003 catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_1003` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_1003`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

## Exercise

### Step 1 — Read the plan

**Work in** · Notebook · **Cells 01–03**

Each product appears in 100,000 orders. Each order has an amount of 10, so both queries should return **10 products**, each with a total of **1,000,000**.

1. Run **Cell 01 · Create orders and products**

```python
from pyspark.sql import functions as F

spark.sql("CREATE SCHEMA IF NOT EXISTS lab_1003.tg117_1003")

(spark.range(0, 1_000_000)
    .withColumn("product_id", F.col("id") % 10)
    .withColumn("amount", F.lit(10))
    .write.mode("overwrite").saveAsTable("lab_1003.tg117_1003.orders"))

(spark.range(0, 10)
    .select(F.col("id").alias("product_id"), F.concat(F.lit("P"), F.col("id")).alias("product_name"))
    .write.mode("overwrite").saveAsTable("lab_1003.tg117_1003.products"))
```

2. Run **Cell 02**. It asks for a join that shuffles both sides, using a **hint**.

**Cell 02 · Plan with a shuffle join**

```python
orders = spark.table("lab_1003.tg117_1003.orders")
products = spark.table("lab_1003.tg117_1003.products")

slow = orders.join(products.hint("merge"), "product_id").groupBy("product_name").agg(F.sum("amount").alias("total"))
slow.explain()
```

Look for `SortMergeJoin` and an `Exchange` with hash partitioning on each input. Those exchanges show where rows would move between workers.

3. Run **Cell 03 · Plan with a broadcast join**

```python
fast = orders.join(F.broadcast(products), "product_id").groupBy("product_name").agg(F.sum("amount").alias("total"))
fast.explain()
```

Look for `BroadcastHashJoin` and `BroadcastExchange` on the products side. This plan avoids shuffling `orders` for the join.

A hint asks Spark to try a strategy. Operator names can vary. Read `slow` and `fast` as labels for the two examples. Only the actual runs can show which took less time.

### Step 2 — Read the query profile

**Work in** · Notebook · **Cell 04**

1. Run **Cell 04 · Run both queries**

```python
display(slow.orderBy("product_name"))
display(fast.orderBy("product_name"))
```

**Expected** · the same 10 rows from both, each with total 1,000,000.

2. Under a result, click **See performance**.
3. In the run history, open the statement to see its query details and profile.
4. Find the join step and the shuffle steps. You can also open **Query History** in the sidebar and select the matching run.
5. Repeat for the second query. Compare the same operations in both profiles.

| Look at | What to compare |
|---|---|
| Scan | How many rows did the query read? |
| Join | Which side moved? How much data crossed the network? |
| Group by | Was there another shuffle after the join? |
| Result | Do both results have the same ten totals? |

**Expected** · each step shows rows and time. If Spark used the hinted joins, look for more data moving at the first join. Compare the actual metrics before deciding which query performed better.

With tables this small, the time difference can be tiny. Read the steps and the rows moved, not only the duration.

### Step 3 — Read less data

**Work in** · Notebook · **Cell 05**

Keep just `product_id` and `amount`. Product 3 accounts for one in ten orders, so the filter should return **100,000 rows**.

1. Run **Cell 05 · Filter and select early**

```python
one = spark.table("lab_1003.tg117_1003.orders").where("product_id = 3").select("product_id", "amount")
print(one.count())
one.explain()
```

You should get **100,000**. In the plan, look for `product_id` and `amount` in the scan. Check whether the reader can apply the filter as it reads the files. A small result alone cannot tell you how much data Spark read.

<details>
<summary><b>Restart the lab</b></summary>

Check that the schema contains only this exercise. This cell removes everything in it. Start again at Step 1.

**Cell 06 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS lab_1003.tg117_1003 CASCADE")
```

</details>

## Where is the extra work?

| What you see | What to check first |
|---|---|
| Many rows read, few returned | Can the filter rule out files earlier? |
| A large shuffle | Are you moving extra columns or joining more rows than needed? |
| Spill to disk | A step ran out of working memory and wrote temporary data to disk |
| One task takes much longer | Check for **skew**, where one key has far more rows than the others |

## Choose compute with cost in mind

| Need | Reasonable choice |
|---|---|
| Scheduled pipeline or job | Serverless for supported tasks, or job compute for a scheduled notebook |
| Many SQL users and dashboards | A SQL warehouse sized to the load, with auto-stop |
| Interactive development | Serverless, or a small all-purpose cluster with auto-termination |

First fix the query, then the data layout, and only then make compute larger.

## Go deeper

<details>
<summary><b>Photon on classic compute (Azure Databricks)</b></summary>

On classic clusters you choose whether to use Photon. It has a higher price per hour and can still cost less for a job if the job finishes much sooner. Measure both.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. Which exchange moves rows by key and which sends copies to workers?
2. When is a broadcast join a good choice?
3. What is the difference between a plan and a profile?

</details>

<details>
<summary><b>Should I cache tables to speed up queries?</b></summary>

Serverless compute does not support the cache commands. Databricks caches data files for you.

</details>

## References

- [Adaptive Query Execution](https://docs.databricks.com/aws/en/optimizations/aqe)
- [Query profile](https://docs.databricks.com/aws/en/sql/user/queries/query-profile)
- [Join hints](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-hints)
- [Photon](https://docs.databricks.com/aws/en/compute/photon)

---

[Course map](../../../README.md) · **Next** · [11.01 — Databricks SQL](../../11_sql_analytics_and_deployment/01_databricks_sql/lesson.md)
