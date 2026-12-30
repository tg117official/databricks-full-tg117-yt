# 02.02 — Compute architecture

**Free Edition**

## What runs a Spark command?

**Compute** supplies memory and processing power. When you ask Apache Spark to add up ten million values, it splits the rows into groups called **partitions**. Different tasks can work on different partitions at the same time.

In this example each value represents an order worth 10. Five categories get equal shares. What should each category total?

```mermaid
flowchart TD
    D["Driver · plan the work"] --> A["Task · one partition"]
    D --> B["Task · another partition"]
    A --> S["Combine sums by category"]
    B --> S
    S --> R["5 totals of 20,000,000"]
```

The **driver** plans the tasks. **Executors** run them on machines called **workers**. The diagram shows two example tasks. Spark chooses how many to use.

For each category, **10,000,000 ÷ 5 = 2,000,000 rows**. At 10 per row, that gives **20,000,000**.

## Choose compute for the work

| Work | What runs it | What starts it |
|---|---|---|
| Explore data in a notebook | Serverless or classic all-purpose compute | You |
| Load data on a schedule | Serverless jobs or a classic job cluster | A job run |
| Build related tables | Serverless or classic pipeline compute | A pipeline update |
| Query a report or dashboard | SQL warehouse (serverless, pro or classic) | A query or a user |

## Who manages the machines?

**Serverless** runs in Databricks’ cloud account. Databricks starts and sizes the machines. This is what you use on Free Edition.

**Classic compute** runs in your cloud account. In a paid workspace such as Azure Databricks, your team chooses the following settings.

| Classic setting | Decision |
|---|---|
| Nodes and size | Use a single node or a driver with workers. Fix the worker count or let it scale. |
| Databricks Runtime | Choose a version of Spark, Delta Lake and bundled libraries. Long-term support (LTS) releases change less often. |
| Access mode | Standard isolates users on shared compute. Dedicated assigns compute to a user or group. |
| Auto-termination | Set how long idle compute can run before it stops. |

Databricks measures usage in Databricks units (DBUs). With classic compute, your cloud provider also bills for machines. A job cluster that ends with the run avoids keeping idle machines on all day.

## What you need

- A Databricks Free Edition workspace.
- A new notebook connected to **Serverless**.

Free Edition has serverless compute only, so classic clusters are explained here but not created.

## Exercise

### Step 1 — Run work that Spark splits

**Work in** · Notebook · **Cells 01–03**

`spark.range` makes a numbered table without any files. You make 10 million rows, group them into 5 categories, and add them up.

1. Run **Cell 01 · Define 10 million rows**

```python
from pyspark.sql import functions as F

orders = (spark.range(0, 10_000_000)
          .withColumn("category", F.col("id") % 5)
          .withColumn("amount", F.lit(10)))
```

**Expected:** the cell finishes almost at once. Nothing has been computed yet: Spark only recorded the steps. This is **lazy evaluation**.

2. Run **Cell 02 · Add the amounts by category**

```python
totals = orders.groupBy("category").agg(F.sum("amount").alias("total")).orderBy("category")
display(totals)
```

**Expected:** 5 rows, each with a total of 20,000,000. An operation that asks for a result is an **action**; the earlier steps are **transformations**.

3. Run **Cell 03 · Show the plan**

```python
totals.explain()
```

**Expected:** a plan with steps that have `ShuffleExchange` in their names. An exchange, also called a **shuffle**, moves rows between tasks so that equal categories meet.

### Step 2 — Look at the compute options

**Work in** · Sidebar and notebook

Different work needs different compute. You look at what your workspace offers.

1. Click the compute selector at the top right of the notebook.

**Expected:** **Serverless** is available.

2. In the left sidebar, click **Compute**.
3. Open the **SQL warehouses** tab.

**Expected:** one small warehouse. A **SQL warehouse** is compute made for SQL queries and dashboards.

4. In the notebook, run **Cell 04 · Show the Spark version**

```python
print(spark.version)
```

**Expected:** a version number. Serverless is updated by Databricks, so the number changes over time.

## Go deeper

<details>
<summary><b>Creating a classic cluster (Azure Databricks)</b></summary>

On a paid workspace, open **Compute** → **Create compute** to see runtime, node type and worker settings. Set auto-termination to limit idle charges.

On classic compute, open the **Spark UI** to inspect jobs, stages and tasks. On serverless compute, use the query profile.

</details>

<details>
<summary><b>Jobs, stages, and tasks</b></summary>

An action usually starts one or more Spark **jobs**. The job is split into **stages** at each shuffle, and each stage into one task per partition.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. What does the driver do, and what do executors do?
2. Why did Cell 01 finish at once?
3. Which compute would you use for a nightly job?

</details>

<details>
<summary><b>Does serverless mean there are no servers?</b></summary>

No. Servers exist, but Databricks starts, sizes, and stops them for you.

</details>

## References

- [Compute](https://docs.databricks.com/aws/en/compute/)
- [Serverless compute limitations](https://docs.databricks.com/aws/en/compute/serverless/limitations)
- [High-level architecture](https://docs.databricks.com/aws/en/getting-started/high-level-architecture)

---

[Course map](../../../README.md) · **Next** · [02.03 — Working with notebooks](../03_working_with_notebooks/lesson.md)
