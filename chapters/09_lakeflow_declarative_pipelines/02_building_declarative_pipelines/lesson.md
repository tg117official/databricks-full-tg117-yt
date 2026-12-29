# 09.02 — Building declarative pipelines

**Free Edition**

## New files, and a total that must stay current

Order files keep arriving. A notebook must track which files it loaded, rebuild the totals, and run the steps in order: after 2 files with 3 orders, the total should be 11,000. How do you define Bronze, Silver, and Gold so that each run processes what is new?

| Orders in the files | Invalid | Expected revenue |
|---:|---:|---:|
| 3 | 0 | 11,000 |

## The big picture

| Dataset type | Keeps | Use it for |
|---|---|---|
| **Streaming table** | Rows already processed plus new ones | Ingesting and appending |
| **Materialized view** | The current result of a query | Joins and totals |
| **Temporary view** | Nothing; it exists inside the run | A named middle step |

```mermaid
flowchart LR
    F["JSON files"] --> B["bronze_orders: streaming table"] --> V["typed_orders: temporary view"] --> S["silver_orders: streaming table"] --> G["gold_city_sales: materialized view"]
```

A normal **view** is saved in the catalog and runs its query each time you read it. A materialized view stores its result and updates it on a pipeline run, processing only the changes when it can.

A normal run processes what is new. A **full refresh** rebuilds from the source, so the source files must still be there.

## What you need

- A Databricks Free Edition workspace.
- A new notebook for the files and checks.
- No other active ETL pipeline. Free Edition allows one of each type.

---

## Exercise

### Step 1 — Create the input files

**Work in** · Notebook · **Cell 01**

The first file holds 2 orders.

1. Run **Cell 01**. It creates the volume and file 1.

**Cell 01 · Create file 1**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.tg117_0902")
spark.sql("CREATE VOLUME IF NOT EXISTS workspace.tg117_0902.landing")
root = "/Volumes/workspace/tg117_0902/landing"

dbutils.fs.put(f"{root}/orders/orders_01.json",
    '{"order_id":"O1","city":"Pune","amount":"1500"}\n{"order_id":"O2","city":"Delhi","amount":"500"}\n', True)
```

### Step 2 — Build the pipeline

**Work in** · Workspace sidebar and pipeline editor · **Cell 02**

The pipeline reads files with Auto Loader, `cloudFiles`. It manages the schema location and checkpoint for you.

1. In the left sidebar, click **New**, then **ETL pipeline**.
2. Name it `tg117_0902_pipeline`.
3. Click the catalog and schema next to the name, and set:

   | Field | Value |
   |---|---|
   | **Default catalog** | `workspace` |
   | **Default schema** | `tg117_0902` |

4. Paste **Cell 02** into the Python source file.

**Cell 02 · Define Bronze, Silver, and Gold**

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

File 2 holds 1 order for Pune worth 9,000. Predict how many rows Bronze processes in the next run.

1. Run **Cell 03**. It writes file 2.

**Cell 03 · Add file 2**

```python
dbutils.fs.put(f"{root}/orders/orders_02.json", '{"order_id":"O3","city":"Pune","amount":"9000"}\n', True)
```

2. In the pipeline editor, click **Run pipeline**.

**Expected:** Bronze and Silver each process 1 new row.

3. Run **Cell 04** in the notebook. It reads Gold.

**Cell 04 · Read the city sales**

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

## Check your understanding

1. Which dataset type would you use for a join of two tables?
2. Why did Bronze process only 1 row in the second run?
3. What does a temporary view store?

## FAQ

<details>
<summary><b>Can I query a pipeline table from a notebook?</b></summary>

Yes. Streaming tables and materialized views are Unity Catalog objects. Temporary views are not.

</details>

## References

- [Streaming tables](https://docs.databricks.com/aws/en/ldp/streaming-tables)
- [Materialized views](https://docs.databricks.com/aws/en/ldp/materialized-views)
- [Python reference](https://docs.databricks.com/aws/en/ldp/developer/python-ref)
