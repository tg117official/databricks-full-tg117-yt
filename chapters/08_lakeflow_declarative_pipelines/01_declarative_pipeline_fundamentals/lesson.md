# 08.01 — Declarative pipeline fundamentals

**Free Edition**

## Does the order of definitions control what runs first?

A total depends on a filtered table. If you calculate it too early, you might read yesterday’s rows. A **declarative pipeline** uses the dependencies in your code to decide what to refresh first.

Today’s input has **5 orders**. One is negative. Both approaches should keep **4 orders** and return **3 city totals**.

## Who decides what runs first?

| Decision | Imperative notebook | Declarative pipeline |
|---|---|---|
| What you write | Read, filter, write and group in order | Define the result of each dataset |
| How order is chosen | You run the cells in sequence | Lakeflow follows the tables each definition reads |
| What happens on a retry | You decide which cells to repeat | The pipeline manages execution and retries many failures |

![Both paths filter five orders down to four and return three totals. The pipeline defines city_sales first but builds orders_clean first.](assets/execution-order.svg)

**Lakeflow Spark Declarative Pipelines** can build `orders_clean` first even when the code defines `city_sales` first. The dependency comes from the read inside `city_sales`.

The older name is **Delta Live Tables (DLT)**. This lab uses `pyspark.pipelines`. A pipeline runs on its own compute and manages datasets. **Lakeflow Jobs** can coordinate a pipeline with other tasks, such as a notebook. Bad code and bad input still need a fix.

## What you need

- A Databricks Free Edition workspace.
- A new notebook for the imperative version.
- Free Edition allows one active pipeline of each type, so delete this lab pipeline after checking its output and before creating another.

## Exercise

### Step 1 — A notebook

**Work in** · Notebook · **Cells 01–03**

You build three tables: 5 raw orders, the valid ones, and a total by city. One order has a negative amount.

1. Run **Cell 01 · Create raw orders**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.tg117_0901")
spark.createDataFrame(
    [("O1", "Pune", 1500), ("O2", "Delhi", 500), ("O3", "Pune", 9000), ("O4", "Delhi", -100), ("O5", "Mumbai", 2500)],
    "order_id STRING, city STRING, amount INT"
).write.mode("overwrite").saveAsTable("workspace.tg117_0901.raw_orders")
```

2. Run **Cell 02 · Build the clean table**

```python
(spark.table("workspace.tg117_0901.raw_orders")
    .where("amount > 0")
    .write.mode("overwrite").saveAsTable("workspace.tg117_0901.notebook_orders_clean"))
```

3. Run **Cell 03 · Build the city totals**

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

### Step 3 — Define the tables

**Work in** · Pipeline source file · **Cell 04**

Each function returns a DataFrame, and the decorator above it says what kind of table it becomes. A **materialized view** stores the result of a query. The code lists `city_sales` first, on purpose. Predict which table is built first.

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

**Expected:** the three city totals match the notebook.

| Result to compare | Notebook | Pipeline |
|---|---:|---:|
| Delhi | 500 | 500 |
| Mumbai | 2,500 | 2,500 |
| Pune | 10,500 | 10,500 |

Both exclude `O4`. The difference is who works out the order of execution.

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

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. Why did the pipeline build `orders_clean` first?
2. What does a dry run do?
3. What does a materialized view store?

</details>

<details>
<summary><b>Do I have to choose between notebooks and pipelines?</b></summary>

No. A job can run both. Pipelines suit table definitions; notebooks suit one-off actions and custom steps.

</details>

## References

- [Lakeflow Spark Declarative Pipelines](https://docs.databricks.com/aws/en/ldp/)
- [Python reference](https://docs.databricks.com/aws/en/ldp/developer/python-ref)
- [Pipeline editor](https://docs.databricks.com/aws/en/ldp/multi-file-editor)

---

[Course map](../../../README.md) · **Next** · [08.02 — Building declarative pipelines](../02_building_declarative_pipelines/lesson.md)
