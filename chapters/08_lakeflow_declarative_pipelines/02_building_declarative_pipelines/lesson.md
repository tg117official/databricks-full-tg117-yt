# 08.02 — Building declarative pipelines

**Free Edition**

## Which datasets update when one new file arrives?

A JSON file has two rows worth **1,500** and **500**. A second file adds **9,000**. Follow one new row through the pipeline and check that the total reaches **11,000**.

**Lakeflow Spark Declarative Pipelines** uses Auto Loader to discover files. The pipeline manages the checkpoint and schema location.

```mermaid
flowchart TD
    A["File 1 · 2 orders"] --> B["bronze_orders"]
    C["File 2 · 1 order"] --> B
    B --> V(["typed_orders"])
    V --> S["silver_orders"]
    S --> G[["gold_city_sales · 11,000"]]
```

| Object | Dataset type | Role |
|---|---|---|
| `bronze_orders` | Streaming table | Append new input |
| `typed_orders` | Temporary view | Convert values inside the pipeline |
| `silver_orders` | Streaming table | Keep rows with positive amounts |
| `gold_city_sales` | Materialized view | Store totals for Pune and Delhi |

A normal view runs its saved query when you read it. A **materialized view** stores results and refreshes them when the pipeline runs. It can process just the changes when possible.

A full refresh rebuilds from the original files. Keep them available.

## What you need

- A Databricks Free Edition workspace.
- A new notebook for the files and checks.
- No other active ETL pipeline. Free Edition allows one of each type. Check **Jobs & Pipelines** for an existing ETL pipeline before creating one.

## Exercise

### Step 1 — Create the input files

**Work in** · Notebook · **Cell 01**

The first file holds 2 orders.

1. Run **Cell 01 · Create file 1**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.tg117_0902")
spark.sql("CREATE VOLUME IF NOT EXISTS workspace.tg117_0902.landing")
root = "/Volumes/workspace/tg117_0902/landing"

dbutils.fs.put(f"{root}/orders/orders_01.json",
    '{"order_id":"O1","city":"Pune","amount":"1500"}\n{"order_id":"O2","city":"Delhi","amount":"500"}\n', True)
```

### Step 2 — Build the pipeline

**Work in** · Workspace sidebar and pipeline editor · **Cell 02**

The `cloudFiles` source reads the first two orders. Follow the four definitions from the file reader to the city totals.

1. In the left sidebar, click **New**, then **ETL pipeline**.
2. Name it `tg117_0902_pipeline`.
3. Click the catalog and schema next to the name, and set:

   | Field | Value |
   |---|---|
   | **Default catalog** | `workspace` |
   | **Default schema** | `tg117_0902` |

4. Paste **Cell 02** into the Python source file.

**Cell 02 · Define the input, types, filter and totals**

```python
from pyspark import pipelines as dp
from pyspark.sql import functions as F

@dp.table
def bronze_orders():
    return (spark.readStream.format("cloudFiles")
            .option("cloudFiles.format", "json")
            .load("/Volumes/workspace/tg117_0902/landing/orders")
            .withColumn("_source_file", F.col("_metadata.file_path")))

@dp.temporary_view
def typed_orders():
    return (spark.readStream.table("bronze_orders")
            .select("order_id", "city", F.col("amount").cast("int").alias("amount")))

@dp.table
def silver_orders():
    return spark.readStream.table("typed_orders").where("amount > 0")

@dp.materialized_view
def gold_city_sales():
    return (spark.read.table("silver_orders")
            .groupBy("city")
            .agg(F.count("*").alias("orders"), F.sum("amount").alias("revenue")))
```

5. Click **Dry run**.

**Expected:** success, with a graph in the order shown in the diagram above.

6. Click **Run pipeline**.

**Expected:** `bronze_orders` and `silver_orders` report 2 rows written.

### Step 3 — Add a file and run again

**Work in** · Notebook for **Cell 03**, then the pipeline editor

File 2 holds 1 order for Pune worth 9,000. Predict how many rows the input table processes in the next run.

1. Run **Cell 03 · Add file 2**

```python
dbutils.fs.put(f"{root}/orders/orders_02.json", '{"order_id":"O3","city":"Pune","amount":"9000"}\n', True)
```

2. In the pipeline editor, click **Run pipeline**.

**Expected:** The input and filtered tables each process 1 new row.

3. In the notebook, run **Cell 04 · Read the city sales**

```python
display(spark.table("workspace.tg117_0902.gold_city_sales").orderBy("city"))
```

**Expected:**

| city | orders | revenue |
|---|---:|---:|
| Delhi | 1 | 500 |
| Pune | 2 | 10,500 |

The revenue adds up to 11,000.

> [!WARNING]
> **Run pipeline with full table refresh** clears the streaming tables and reads the source again. If the source files were removed, that data is lost.

<details>
<summary><b>Restart the lab</b></summary>

1. In **Jobs & Pipelines**, delete `tg117_0902_pipeline`.
2. Run this cell, then start again at Step 1.

**Cell 05 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS workspace.tg117_0902 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>The same pipeline in SQL</b></summary>

```text
CREATE OR REFRESH STREAMING TABLE bronze_orders AS
SELECT *, _metadata.file_path AS _source_file
FROM STREAM read_files('/Volumes/workspace/tg117_0902/landing/orders', format => 'json');

CREATE OR REFRESH MATERIALIZED VIEW gold_city_sales AS
SELECT city, COUNT(*) AS orders, SUM(CAST(amount AS INT)) AS revenue
FROM bronze_orders
GROUP BY city;
```

</details>

<details>
<summary><b>Triggered and continuous pipelines</b></summary>

A **triggered** pipeline processes what is waiting and stops. A **continuous** pipeline keeps running to keep tables fresh, and costs more.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. Which dataset type would you use for a join of two tables?
2. Why did the input table process only 1 row in the second run?
3. What does a temporary view store?

</details>

<details>
<summary><b>Can I query a pipeline table from a notebook?</b></summary>

Yes. Streaming tables and materialized views are Unity Catalog objects. Temporary views are not.

</details>

## References

- [Streaming tables](https://docs.databricks.com/aws/en/ldp/streaming-tables)
- [Materialized views](https://docs.databricks.com/aws/en/ldp/materialized-views)
- [Python reference](https://docs.databricks.com/aws/en/ldp/developer/python-ref)

---

[Course map](../../../README.md) · **Next** · [08.03 — Data quality and monitoring](../03_data_quality_and_monitoring/lesson.md)
