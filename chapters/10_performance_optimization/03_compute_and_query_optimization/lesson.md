# 10.03 — Compute and query optimization

**Free Edition**

## Which side of a join should Spark move?

One table has a million rows. The other has ten. A **shuffle** moves rows across the network to bring matching keys together. A **broadcast join** sends a copy of the small table to each worker so the large side can stay in place.

```mermaid
flowchart TD
    A["1,000,000 orders + 10 products"] --> S["Sort merge · shuffle both sides"]
    A --> B["Broadcast · copy 10 products"]
    S --> R["10 product totals"]
    B --> R
```

## Read the plan, then check the run

| Question | Databricks tool | What to look for |
|---|---|---|
| Which join is planned? | Spark query plan | Sort merge join and `Exchange` on both sides, or a broadcast hash join |
| What actually happened? | Query profile | Rows, shuffle data and time for each operator |
| Is the answer still correct? | Notebook results | Both queries return 10 totals of 1,000,000 |

A broadcast can avoid shuffling orders for the join. Grouping by product can still move rows. Adaptive query execution can change the plan during a run, and operator names vary.

**Photon** accelerates supported queries on serverless compute and SQL warehouses. Use the profile to check how the query actually ran.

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

**Expected:** a plan with a sort merge join and an `Exchange` on both sides. `Exchange` is a shuffle.

3. Run **Cell 03 · Plan with a broadcast join**

```python
fast = orders.join(F.broadcast(products), "product_id").groupBy("product_name").agg(F.sum("amount").alias("total"))
fast.explain()
```

**Expected:** a broadcast hash join, with no shuffle of `orders` for the join.

Spark often picks a broadcast join for a small table by itself. You use the hints here to compare the two.

### Step 2 — Read the query profile

**Work in** · Notebook · **Cell 04**

1. Run **Cell 04 · Run both queries**

```python
display(slow.orderBy("product_name"))
display(fast.orderBy("product_name"))
```

**Expected:** the same 10 rows from both, each with total 1,000,000.

2. Under a result, click **See performance**.
3. In the run history, open the statement to see its query details and profile.
4. Find the join step and the shuffle steps.

**Expected:** each step shows rows and time. If Spark used the hinted joins, look for more data moving at the first join. Compare the actual metrics before deciding which query performed better.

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

**Expected:** 100000, and a plan whose scan lists only the needed columns and a pushed filter.

<details>
<summary><b>Restart the lab</b></summary>

Run this cell, then start again at Step 1.

**Cell 06 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS lab_1003.tg117_1003 CASCADE")
```

</details>

## Choose compute with cost in mind

| Need | Reasonable choice |
|---|---|
| Scheduled pipeline or job | Serverless or job compute, which stops afterwards |
| Many SQL users and dashboards | A SQL warehouse sized to the load, with auto-stop |
| Interactive development | Serverless, or a small all-purpose cluster with auto-termination |

First fix the query, then the data layout, and only then make compute larger.

## Go deeper

<details>
<summary><b>Signs to look for in a profile</b></summary>

| Sign | Likely cause |
|---|---|
| Far more rows read than returned | Filter not applied early, or poor layout |
| Much time in shuffle | Large joins or aggregations |
| Spill to disk | Not enough memory for a step |
| One task far slower than the rest | **Skew**: one key has much more data |

</details>

<details>
<summary><b>Photon on classic compute (Azure Databricks)</b></summary>

On classic clusters you choose whether to use Photon. It has a higher price per hour and can still cost less for a job if the job finishes much sooner. Measure both.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. What does `Exchange` mean in a plan?
2. When is a broadcast join a good choice?
3. What is the difference between a plan and a profile?

</details>

<details>
<summary><b>Should I cache tables to speed up queries?</b></summary>

Serverless compute does not support the cache commands. Databricks caches data files for you.

</details>

## References

- [Query profile](https://docs.databricks.com/aws/en/sql/user/queries/query-profile)
- [Join hints](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-hints)
- [Photon](https://docs.databricks.com/aws/en/compute/photon)

---

[Course map](../../../README.md) · **Next** · [11.01 — Databricks SQL](../../11_sql_analytics_and_deployment/01_databricks_sql/lesson.md)
