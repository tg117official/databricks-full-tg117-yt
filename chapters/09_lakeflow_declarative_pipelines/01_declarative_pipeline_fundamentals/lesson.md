# 09.01 — Declarative pipeline fundamentals

**Free Edition**

## The notebook that must run in the right order

A notebook builds Silver from Bronze and Gold from Silver. Someone runs the Gold cell first, and it reports the 3 rows from yesterday instead of today's 5. How do you describe the tables you want and let the platform work out the order?

| Cell order | Rows in Gold input |
|---|---:|
| Silver, then Gold | 5 |
| Gold before Silver | 3, yesterday's |

## The big picture

**Imperative** code says how and in what order to do each action. **Declarative** code says what each table should contain. **Lakeflow Spark Declarative Pipelines** reads those definitions, finds which table depends on which, and runs them in that order.

```mermaid
flowchart LR
    R["raw_orders"] --> S["orders_clean"] --> G["city_sales"]
```

| | Notebook (imperative) | Pipeline (declarative) |
|---|---|---|
| You write | Reads, transforms, writes | A function that returns each table |
| Order | The order you run cells | Worked out from what each table reads |
| Rerun and retry | You handle it | The pipeline handles much of it |

The older name **Delta Live Tables (DLT)** still appears in articles and code. New code imports `pyspark.pipelines`.

| Who | Manages |
|---|---|
| A **Lakeflow pipeline** | The datasets and the order between them |
| A **Lakeflow job** (Chapter 10) | Broad tasks, such as run this pipeline, then this notebook |

A pipeline runs on its own compute. It retries many failures, but it can't fix bad code or bad data.

## What you need

- A Databricks Free Edition workspace.
- A new notebook for the imperative version.
- Free Edition allows one active pipeline of each type, so delete the lab pipeline when you finish.

---

## Exercise

### Step 1 — Approach 1: a notebook

**Work in** · Notebook · **Cells 01–03**

You build three tables: 5 raw orders, the valid ones, and a total by city. One order has a negative amount.

1. Run **Cell 01**. It creates the raw orders.

**Cell 01 · Create raw orders**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.tg117_0901")
spark.createDataFrame(
    [("O1", "Pune", 1500), ("O2", "Delhi", 500), ("O3", "Pune", 9000), ("O4", "Delhi", -100), ("O5", "Mumbai", 2500)],
    "order_id STRING, city STRING, amount INT"
).write.mode("overwrite").saveAsTable("workspace.tg117_0901.raw_orders")
```

2. Run **Cell 02**. It builds the clean table.

**Cell 02 · Build the clean table**

```python
(spark.table("workspace.tg117_0901.raw_orders")
    .where("amount > 0")
    .write.mode("overwrite").saveAsTable("workspace.tg117_0901.notebook_orders_clean"))
```

3. Run **Cell 03**. It builds the total.

**Cell 03 · Build the city totals**

```python
(spark.table("workspace.tg117_0901.notebook_orders_clean")
    .groupBy("city").sum("amount").withColumnRenamed("sum(amount)", "revenue")
    .write.mode("overwrite").saveAsTable("workspace.tg117_0901.notebook_city_sales"))
display(spark.table("workspace.tg117_0901.notebook_city_sales").orderBy("city"))
```

**Expected:** Delhi 500, Mumbai 2500, Pune 10500. It works only because you ran Cell 02 before Cell 03.

### Step 2 — Create a pipeline

**Work in** · Workspace sidebar and pipeline editor

A pipeline has source files that define tables, and settings that say where to create them.

1. In the left sidebar, click **New**, then **ETL pipeline**.
2. Click the pipeline name at the top and type `tg117_0901_pipeline`.
3. Click the catalog and schema next to the name, and set:

   | Field | Value |
   |---|---|
   | **Default catalog** | `workspace` |
   | **Default schema** | `tg117_0901` |

4. If the editor asks how to start, choose to start with an empty Python file.

### Step 3 — Approach 2: define the tables

**Work in** · Pipeline source file · **Cell 04**

Each function returns a DataFrame, and the decorator above it says what kind of table it becomes. A **materialized view** stores the result of a query. The code lists the Gold table first, on purpose. Predict which table is built first.

1. Paste **Cell 04** into the Python source file.

**Cell 04 · Define the pipeline**

```python
from pyspark import pipelines as dp
from pyspark.sql import functions as F

@dp.materialized_view
def city_sales():
    return spark.read.table("orders_clean").groupBy("city").agg(F.sum("amount").alias("revenue"))

@dp.materialized_view
def orders_clean():
    return spark.read.table("raw_orders").where("amount > 0")
```

2. Click **Dry run**.

**Expected:** the run succeeds, and the graph shows `orders_clean` before `city_sales`. A dry run checks the definitions and writes no data.

3. Click **Run pipeline**.

**Expected:** both tables finish. `orders_clean` has 4 rows and `city_sales` has 3.

4. In a new notebook cell, run **Cell 05**. It reads the result.

**Cell 05 · Read the pipeline result**

```python
display(spark.table("workspace.tg117_0901.city_sales").orderBy("city"))
```

**Expected:** Delhi 500, Mumbai 2500, Pune 10500, the same as the notebook.

**Check your result.**

| | Notebook | Pipeline |
|---|---|---|
| Totals | Same | Same |
| You chose the order | Yes | No |

<details>
<summary><b>Restart the lab</b></summary>

1. In **Jobs & Pipelines**, delete `tg117_0901_pipeline`.
2. Run this cell.

**Cell 06 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS workspace.tg117_0901 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>Where the dependency comes from</b></summary>

`spark.read.table("orders_clean")` names a dataset that the same pipeline defines. The pipeline reads all definitions first, builds a graph, and then runs it. That is why you must not call actions such as `count` or `write` inside these functions.

</details>

## Check your understanding

1. Why did the pipeline build `orders_clean` first?
2. What does a dry run do?
3. What does a materialized view store?

## FAQ

<details>
<summary><b>Do I have to choose between notebooks and pipelines?</b></summary>

No. A job can run both. Pipelines suit table definitions; notebooks suit one-off actions and custom steps.

</details>

## References

- [Lakeflow Spark Declarative Pipelines](https://docs.databricks.com/aws/en/ldp/)
- [Python reference](https://docs.databricks.com/aws/en/ldp/developer/python-ref)
- [Pipeline editor](https://docs.databricks.com/aws/en/ldp/multi-file-editor)
