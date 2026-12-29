# 08.02 — Auto Loader

**Free Edition**

## A new order file every few minutes

The order app drops a JSON file into a folder every few minutes. A job that reads the folder reads 2 files, then 3, then 4, loading the old ones again each time. How do you load each file once, however many arrive?

| Run | Files in the folder | Orders a folder read loads | New orders |
|---|---:|---:|---:|
| First | 1 | 2 | 2 |
| Second | 2 | 3 | 1 |

## The big picture

**Auto Loader** is a Databricks streaming source named `cloudFiles`. It finds new files in a folder and reads each of them once. It keeps two things:

| Location | Holds |
|---|---|
| **Schema location** | The column names and types it found |
| **Checkpoint** | Which files are already loaded |

```mermaid
flowchart LR
    F["Volume folder: JSON files"] --> A["Auto Loader"] --> T["Bronze table"]
    A --- S["Schema location"]
    A --- C["Checkpoint"]
```

Auto Loader handles one job, reading new files. Cleaning and publishing are still your code.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the folders and the first file.

---

## Exercise

### Step 1 — Create the first file

**Work in** · Notebook · **Cell 01**

The first file holds 2 orders, one JSON object on each line.

1. Run **Cell 01**. It creates the volume and the file.

**Cell 01 · Create the landing folder and file 1**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.tg117_0802")
spark.sql("CREATE VOLUME IF NOT EXISTS workspace.tg117_0802.files")
root = "/Volumes/workspace/tg117_0802/files"

dbutils.fs.put(f"{root}/landing/orders_01.json",
    '{"order_id":"O1","city":"Pune","amount":1500}\n{"order_id":"O2","city":"Delhi","amount":500}\n', True)
```

### Step 2 — Load with Auto Loader

**Work in** · Notebook · **Cells 02–04**

The load reads JSON, records the source file, and writes a Delta table. JSON columns are read as text unless you ask Auto Loader to infer types.

1. Run **Cell 02**. It defines the load.

**Cell 02 · Define the Auto Loader load**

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
        .toTable("workspace.tg117_0802.orders_bronze")
        .awaitTermination())
    print(spark.table("workspace.tg117_0802.orders_bronze").count())
```

2. Run **Cell 03**.

**Cell 03 · Run the first load**

```python
load_orders()
```

**Expected:** 2.

3. Run **Cell 04**. It shows the loaded rows.

**Cell 04 · Look at the table**

```python
display(spark.table("workspace.tg117_0802.orders_bronze").orderBy("order_id"))
```

**Expected:** `order_id`, `city`, `amount` as a number, `_source_file` ending in `orders_01.json`, and an extra column `_rescued_data` that is empty.

### Step 3 — Add more files

**Work in** · Notebook · **Cells 05–07**

Two more files arrive, with 1 order and 2 orders. Predict the count after the next run.

1. Run **Cell 05**. It writes files 2 and 3.

**Cell 05 · Add two files**

```python
dbutils.fs.put(f"{root}/landing/orders_02.json", '{"order_id":"O3","city":"Pune","amount":9000}\n', True)
dbutils.fs.put(f"{root}/landing/orders_03.json",
    '{"order_id":"O4","city":"Mumbai","amount":2500}\n{"order_id":"O5","city":"Delhi","amount":300}\n', True)
```

2. Run **Cell 06**.

**Cell 06 · Load the new files**

```python
load_orders()
```

**Expected:** 5. Only the two new files were read.

3. Run **Cell 07**. It runs once more with no new file.

**Cell 07 · Run with nothing new**

```python
load_orders()
```

**Expected:** 5.

4. In a new cell, run **Cell 08**. It counts rows for each file.

**Cell 08 · Count rows by source file**

```python
display(spark.table("workspace.tg117_0802.orders_bronze")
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
spark.sql("DROP SCHEMA IF EXISTS workspace.tg117_0802 CASCADE")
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

<details>
<summary><b>Auto Loader or COPY INTO</b></summary>

`COPY INTO` is a SQL command that suits scheduled loads of a modest number of files. Auto Loader scales to very many files, handles schema changes, and works as a stream. Databricks recommends Auto Loader for incremental file ingestion.

</details>

## Check your understanding

1. What are the schema location and the checkpoint for?
2. Why was nothing loaded in Cell 07?
3. What happens to JSON types if you leave out `inferColumnTypes`?

## FAQ

<details>
<summary><b>Do I need to set up cloud notifications for this lab?</b></summary>

No. The default mode lists the folder.

</details>

## References

- [Auto Loader](https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/)
- [Auto Loader options](https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/options)
- [Schema inference and evolution](https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/schema)
