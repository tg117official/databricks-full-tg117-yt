# 07.02 — Auto Loader

**Free Edition**

## How can you read only the new files?

Start with one file holding two rows. Two more files arrive with three rows between them. Reading the whole folder again would repeat the first two rows.

**Auto Loader** is the Databricks streaming source `cloudFiles`. It discovers new files and remembers progress across runs.

![Run 1 adds two orders. Run 2 loads one order from file 2 and two from file 3. A retry leaves the total at five.](assets/file-arrivals.svg)

## What persists when the stream stops?

```mermaid
flowchart TD
    F["landing · JSON files"] --> A["Auto Loader"]
    A --> S["schema · types"]
    A --> C["checkpoint · progress"]
    A --> T["orders_bronze"]
```

The **schema location** keeps column names and types. The **checkpoint** tracks which files the stream has processed. The Delta table holds the rows.

Use **`COPY INTO`** for a modest scheduled file load in SQL. Choose **Auto Loader** for growing folders and schema changes. Both leave the cleaning and reporting rules to your code.

On Free Edition, `availableNow` processes the files waiting at the start of a run and then stops.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the folders and the first file.

Create `lab_0702` in Catalog Explorer before running the first cell. Reserve `tg117_0702` inside it for this exercise.

<details>
<summary><b>Create the lab_0702 catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_0702` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_0702`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

## Exercise

### Step 1 — Create the first file

**Work in** · Notebook · **Cell 01**

The first file holds 2 orders, one JSON object on each line.

1. Run **Cell 01 · Create the landing folder and file 1**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS lab_0702.tg117_0702")
spark.sql("CREATE VOLUME IF NOT EXISTS lab_0702.tg117_0702.files")
root = "/Volumes/lab_0702/tg117_0702/files"

dbutils.fs.put(f"{root}/landing/orders_01.json",
    '{"order_id":"O1","city":"Pune","amount":1500}\n{"order_id":"O2","city":"Delhi","amount":500}\n', True)
```

### Step 2 — Load with Auto Loader

**Work in** · Notebook · **Cells 02–04**

The load reads JSON, records the source file, and writes a Delta table. JSON columns are read as text unless you ask Auto Loader to infer types.

1. Run **Cell 02 · Define the Auto Loader load**

```python
from pyspark.sql import functions as F

def load_orders():
    (spark.readStream
        .format("cloudFiles")
        .option("cloudFiles.format", "json")
        .option("cloudFiles.inferColumnTypes", "true")
        .option("cloudFiles.schemaLocation", f"{root}/schema")
        .load(f"{root}/landing")
        .withColumn("_source_file", F.col("_metadata.file_path"))
        .writeStream
        .option("checkpointLocation", f"{root}/checkpoint")
        .trigger(availableNow=True)
        .toTable("lab_0702.tg117_0702.orders_bronze")
        .awaitTermination())
    print(spark.table("lab_0702.tg117_0702.orders_bronze").count())
```

2. Run **Cell 03 · Run the first load**

```python
load_orders()
```

**Expected:** 2.

3. Run **Cell 04 · Look at the table**

```python
display(spark.table("lab_0702.tg117_0702.orders_bronze").orderBy("order_id"))
```

**Expected:** `order_id`, `city`, `amount` as a number, `_source_file` ending in `orders_01.json`, and an extra column `_rescued_data` that is empty.

### Step 3 — Add more files

**Work in** · Notebook · **Cells 05–07**

Two more files arrive, with 1 order and 2 orders. Predict the count after the next run.

1. Run **Cell 05 · Add two files**

```python
dbutils.fs.put(f"{root}/landing/orders_02.json", '{"order_id":"O3","city":"Pune","amount":9000}\n', True)
dbutils.fs.put(f"{root}/landing/orders_03.json",
    '{"order_id":"O4","city":"Mumbai","amount":2500}\n{"order_id":"O5","city":"Delhi","amount":300}\n', True)
```

2. Run **Cell 06 · Load the new files**

```python
load_orders()
```

**Expected:** 5. Only the two new files were read.

3. Run **Cell 07 · Run with nothing new**

```python
load_orders()
```

**Expected:** 5.

4. In a new cell, run **Cell 08**. It counts rows for each file.

**Cell 08 · Count rows by source file**

```python
display(spark.table("lab_0702.tg117_0702.orders_bronze")
    .groupBy(F.element_at(F.split("_source_file", "/"), -1).alias("file"))
    .count()
    .orderBy("file"))
```

**Expected:** `orders_01.json` 2, `orders_02.json` 1, `orders_03.json` 2. Each file was loaded once.

> [!NOTE]
> Auto Loader tracks files. If a file that was already loaded is overwritten with new content, it is not read again by default. Give each new delivery a new file name.

<details>
<summary><b>Restart the lab</b></summary>

Run this cell, then start again at Step 1. Removing the checkpoint and the table together is what makes a clean restart.

**Cell 09 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS lab_0702.tg117_0702 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>How Auto Loader finds files</b></summary>

| Mode | How it works | Use |
|---|---|---|
| Directory listing (default) | Lists the folder | Simple setups |
| File events | The cloud storage notifies of new files | Very large folders |

Both load each file once.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. What are the schema location and the checkpoint for?
2. Why was nothing loaded in Cell 07?
3. What happens to JSON types if you leave out `inferColumnTypes`?

</details>

<details>
<summary><b>Do I need to set up cloud notifications for this lab?</b></summary>

No. The default mode lists the folder.

</details>

## References

- [Auto Loader](https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/)
- [Auto Loader options](https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/options)
- [Schema inference and evolution](https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/schema)

---

[Course map](../../../README.md) · **Next** · [07.03 — Streaming reliability](../03_streaming_reliability/lesson.md)
