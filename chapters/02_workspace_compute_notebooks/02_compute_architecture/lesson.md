# 02.02 — Compute architecture

**Free Edition**

## The same 10 million rows, one machine or many

A loop on one machine adds up 10 million order amounts one at a time. Spark splits the same work into parts that run side by side. What runs those parts, and which kind of compute should a job use?

| Way of working | Who does the work |
|---|---|
| Python loop | One process, one row at a time |
| Spark | A driver that plans, and executors that work on parts in parallel |

## The big picture

A Spark program has one **driver**, which turns your code into **tasks**, and **executors**, which run the tasks. A **worker** is a machine that hosts executors. A **partition** is one part of the data; one task processes one partition.

```mermaid
flowchart TD
    N["Your notebook"] --> D["Driver: plans the work"]
    D --> E1["Executor: tasks on some partitions"]
    D --> E2["Executor: tasks on other partitions"]
    E1 --> D
    E2 --> D
```

The **Databricks Runtime** is the software on that compute: Apache Spark, Delta Lake, libraries, and Databricks improvements, released as versions.

## Choose the compute

Start from the work you have.

| Work | Compute to use | Who starts it |
|---|---|---|
| Developing in a notebook | **Serverless**, or a classic **all-purpose** cluster when you need custom settings or libraries | You |
| Scheduled data loads | **Serverless** jobs, or a classic **job** cluster that ends with the run | The job |
| A declarative data pipeline (Chapter 09) | **Serverless** or classic **pipeline** compute | The pipeline |
| SQL queries, dashboards, BI tools | A **SQL warehouse**: serverless, pro, or classic | You or a query |

Two choices are separate. The **kind of work** is in the table above. **Who manages the machines** is the other: with **serverless**, the machines run in Databricks' cloud account and start quickly; with **classic**, they run in your cloud account and you choose them.

```mermaid
flowchart LR
    CP["Control plane: workspace, notebooks, job scheduler"] --> S["Serverless compute in Databricks' account"]
    CP --> C["Classic compute in your cloud account"]
    S --> D["Data in cloud storage"]
    C --> D
```

<details>
<summary><b>Settings you choose on classic compute</b></summary>

| Setting | What it decides |
|---|---|
| Single node or multi node | Whether there are separate workers |
| Fixed size or autoscaling | Whether the number of workers changes with the load |
| Runtime version | Which Spark and library versions you get. A long-term support (LTS) release changes less often |
| Access mode | **Standard** can be shared by users with isolation; **Dedicated** belongs to one user or group |
| Auto-termination | How long it may sit idle before it stops |

Databricks bills use in **DBUs**, a unit of processing. On classic compute your cloud provider also bills the machines.

</details>

A common cost rule: don't run a scheduled job on an all-purpose cluster that stays on all day.

## What you need

- A Databricks Free Edition workspace.
- A new notebook connected to **Serverless**.

Free Edition has serverless compute only, so classic clusters are explained here but not created.

---

## Exercise

### Step 1 — Run work that Spark splits

**Work in** · Notebook · **Cells 01–03**

`spark.range` makes a numbered table without any files. You make 10 million rows, group them into 5 categories, and add them up.

1. Run **Cell 01**. It defines the data.

**Cell 01 · Define 10 million rows**

```python
from pyspark.sql import functions as F

orders = (spark.range(0, 10_000_000)
          .withColumn("category", F.col("id") % 5)
          .withColumn("amount", F.lit(10)))
```

**Expected:** the cell finishes almost at once. Nothing has been computed yet: Spark only recorded the steps. This is **lazy evaluation**.

2. Run **Cell 02**. It asks for a result, so Spark now does the work.

**Cell 02 · Add the amounts by category**

```python
totals = orders.groupBy("category").agg(F.sum("amount").alias("total")).orderBy("category")
display(totals)
```

**Expected:** 5 rows, each with a total of 20,000,000. An operation that asks for a result is an **action**; the earlier steps are **transformations**.

3. Run **Cell 03**. It shows the plan Spark made.

**Cell 03 · Show the plan**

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

4. Run **Cell 04** in the notebook. It shows the Spark version you run on.

**Cell 04 · Show the Spark version**

```python
print(spark.version)
```

**Expected:** a version number. Serverless is updated by Databricks, so the number changes over time.

## Go deeper

<details>
<summary><b>Creating a classic cluster (Azure Databricks)</b></summary>

On a paid workspace, **Compute** has a **Create compute** button. The choices that matter most are the runtime version (pick a long-term support, LTS, release), the node type, the number of workers or autoscaling range, and **auto-termination** after idle minutes. Always set auto-termination. Classic clusters cost money while they run.

Classic compute also gives you the **Spark UI**, with jobs, stages, and tasks. Serverless compute does not; use the query profile instead, shown in Chapter 11.

</details>

<details>
<summary><b>Jobs, stages, and tasks</b></summary>

An action usually starts one or more Spark **jobs**. The job is split into **stages** at each shuffle, and each stage into one task per partition.

</details>

## Check your understanding

1. What does the driver do, and what do executors do?
2. Why did Cell 01 finish at once?
3. Which compute would you use for a nightly job?

## FAQ

<details>
<summary><b>Does serverless mean there are no servers?</b></summary>

No. Servers exist, but Databricks starts, sizes, and stops them for you.

</details>

## References

- [Compute](https://docs.databricks.com/aws/en/compute/)
- [Serverless compute limitations](https://docs.databricks.com/aws/en/compute/serverless/limitations)
- [High-level architecture](https://docs.databricks.com/aws/en/getting-started/high-level-architecture)
