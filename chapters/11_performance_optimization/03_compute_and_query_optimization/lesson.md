# 11.03 — Compute and query optimization

**Free Edition**

## A join that moves a million rows to meet ten

A report joins 1 million orders to a table of 10 products. Without help, Spark may move both tables across the network to bring matching keys together. How do you see what a query does and make it do less?

| Table | Rows | Cheapest to move |
|---|---:|---|
| `orders` | 1,000,000 | No |
| `products` | 10 | Yes |

## The big picture

A **query plan** lists the steps Spark will take. The **query profile** shows what each step did when the query ran. A **shuffle** moves rows between tasks and is often the costliest step. A **broadcast join** copies the small table to every task instead.

```mermaid
flowchart LR
    Q["Query"] --> P["Plan: what Spark intends"] --> X["Run"] --> R["Profile: rows and time per step"]
```

**Photon** is Databricks' faster query engine. It is used by serverless compute and SQL warehouses.

The **optimizer** chooses a plan, and **adaptive query execution** can change it while the query runs. Plan and operator names differ between versions.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data.

The Spark UI is not available on serverless compute, so this lesson uses the query plan and query profile.

---

## Exercise

### Step 1 — Read the plan

**Work in** · Notebook · **Cells 01–03**

1. Run **Cell 01**. It creates both tables.

**Cell 01 · Create orders and products**

```python
from pyspark.sql import functions as F

spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.tg117_1103")

(spark.range(0, 1_000_000)
    .withColumn("product_id", F.col("id") % 10)
    .withColumn("amount", F.lit(10))
    .write.mode("overwrite").saveAsTable("workspace.tg117_1103.orders"))

(spark.range(0, 10)
    .select(F.col("id").alias("product_id"), F.concat(F.lit("P"), F.col("id")).alias("product_name"))
    .write.mode("overwrite").saveAsTable("workspace.tg117_1103.products"))
```

2. Run **Cell 02**. It asks for a join that shuffles both sides, using a **hint**.

**Cell 02 · Plan with a shuffle join**

```python
orders = spark.table("workspace.tg117_1103.orders")
products = spark.table("workspace.tg117_1103.products")

slow = orders.join(products.hint("merge"), "product_id").groupBy("product_name").agg(F.sum("amount").alias("total"))
slow.explain()
```

**Expected:** a plan with a sort merge join and an `Exchange` on both sides. `Exchange` is a shuffle.

3. Run **Cell 03**. It asks Spark to broadcast the small table.

**Cell 03 · Plan with a broadcast join**

```python
fast = orders.join(F.broadcast(products), "product_id").groupBy("product_name").agg(F.sum("amount").alias("total"))
fast.explain()
```

**Expected:** a broadcast hash join, with no shuffle of `orders` for the join.

Spark often picks a broadcast join for a small table by itself. You use the hints here to compare the two.

### Step 2 — Read the query profile

**Work in** · Notebook · **Cell 04**

1. Run **Cell 04**. It runs both queries.

**Cell 04 · Run both queries**

```python
display(slow.orderBy("product_name"))
display(fast.orderBy("product_name"))
```

**Expected:** the same 10 rows from both, each with total 1,000,000.

2. Under a result, click **See performance**, and open the query.
3. Find the join step and the shuffle steps.

**Expected:** each step shows its rows and time. The first query has more data moved than the second.

With tables this small, the time difference can be tiny. Read the steps and the rows moved, not only the duration.

### Step 3 — Read less data

**Work in** · Notebook · **Cell 05**

The cheapest row is the one you never read. You filter early and select only the columns you need.

1. Run **Cell 05**. It reads two columns for one product.

**Cell 05 · Filter and select early**

```python
one = spark.table("workspace.tg117_1103.orders").where("product_id = 3").select("product_id", "amount")
print(one.count())
one.explain()
```

**Expected:** 100000, and a plan whose scan lists only the needed columns and a pushed filter.

<details>
<summary><b>Restart the lab</b></summary>

Run this cell, then start again at Step 1.

**Cell 06 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS workspace.tg117_1103 CASCADE")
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

## Check your understanding

1. What does `Exchange` mean in a plan?
2. When is a broadcast join a good choice?
3. What is the difference between a plan and a profile?

## FAQ

<details>
<summary><b>Should I cache tables to speed up queries?</b></summary>

Serverless compute does not support the cache commands. Databricks caches data files for you.

</details>

## References

- [Query profile](https://docs.databricks.com/aws/en/sql/user/queries/query-profile)
- [Join hints](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-hints)
- [Photon](https://docs.databricks.com/aws/en/compute/photon)
