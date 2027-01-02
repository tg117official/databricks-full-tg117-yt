# 04.01 — Delta Lake fundamentals

**Free Edition**

## What is Delta Lake?

Imagine a job saves four order lines, fails somewhere later and is run again. Now your table has eight rows. Which write added the extra four, and what did the table hold before it?

A folder of files can’t easily tell you. **Delta Lake** can, because it keeps a record of every change to a table.

| Term | Meaning | In this lesson |
|---|---|---|
| Parquet | A file format that stores data column by column | The files that hold your order lines |
| Transaction log | A list of the changes made to a table | The `_delta_log` folder |
| Version | The table as it stood after one change | Version 0, then version 1 |

Put simply, a Delta table is **Parquet files plus a transaction log**.

## What does the log tell a reader?

Write the same four rows twice. The names below are shortened to keep the picture clear. The actual file names are longer.

```mermaid
flowchart TD
    D["delta/"] --> A["A.parquet · 4 rows"]
    D --> B["B.parquet · 4 rows"]
    D --> L["_delta_log/"]
    L --> X["0.json · add A"]
    L --> Y["1.json · add B"]
```

| What you read | Files used | Rows returned |
|---|---|---:|
| Plain Parquet after both writes | Both data files in the folder | 8 |
| Delta version 0 | A | **4** |
| Delta version 1 | A and B | **8** |

Both formats return 8 rows today. Delta can also show you the 4 rows from before the second write.

The log lists which files belong to each version. That also makes `UPDATE` and `DELETE` possible. For example, an update could replace file A with a new file C. The current version would then use **B and C**, while A stays available for older reads.

You’ll look inside the folders first, then check the history of a table.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the schema and the volume. For a cell marked SQL, switch the cell language to **SQL**.

Create `lab_0401` in Catalog Explorer before running the first cell. Reserve `tg117_0401` inside it for this exercise.

<details>
<summary><b>Create the lab_0401 catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_0401` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_0401`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

## Exercise

### Step 1 — Write plain Parquet

**Work in** · Notebook · **Cells 01–03**

You keep the files in a **volume**, a governed folder in Unity Catalog, so that you can list them. The data is 4 order lines. You write them once and then again, as a job that was retried would.

1. Run **Cell 01**. It creates the schema and the volume, and clears old lab files.

**Cell 01 · Create the lab schema and volume**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS lab_0401.tg117_0401")
spark.sql("CREATE VOLUME IF NOT EXISTS lab_0401.tg117_0401.files")
root = "/Volumes/lab_0401/tg117_0401/files"
for folder in ["parquet", "delta"]:
    dbutils.fs.rm(f"{root}/{folder}", True)
```

2. Run **Cell 02**. It writes the 4 lines to a Parquet folder twice and counts them.

**Cell 02 · Write Parquet twice**

```python
orders = spark.createDataFrame(
    [("O1", "Keyboard", 1500), ("O2", "Mouse", 500), ("O3", "Monitor", 9000), ("O4", "Webcam", 2500)],
    "order_id STRING, product STRING, amount INT")

orders.coalesce(1).write.mode("append").parquet(f"{root}/parquet")
orders.coalesce(1).write.mode("append").parquet(f"{root}/parquet")
print(spark.read.parquet(f"{root}/parquet").count())
```

**Expected:** 8.

3. Run **Cell 03 · List the Parquet folder**

```python
def show_files(path):
    for name in sorted(f.name for f in dbutils.fs.ls(path)):
        print(name)

show_files(f"{root}/parquet")
```

**Expected:** two data files ending in `.parquet`, plus marker files. A reader takes every data file it finds. Nothing says which one is the accident.

### Step 2 — Write Delta and read the log

**Work in** · Notebook · **Cells 04–07**

Now you do the same two writes in Delta format. `coalesce(1)` asks for one data file per write, so the files are easy to follow. Predict first: how many entries will the log have?

1. Run **Cell 04**. It writes the same lines twice as Delta.

**Cell 04 · Write Delta twice**

```python
orders.coalesce(1).write.format("delta").mode("append").save(f"{root}/delta")
orders.coalesce(1).write.format("delta").mode("append").save(f"{root}/delta")
print(spark.read.format("delta").load(f"{root}/delta").count())
```

**Expected:** 8. Delta does not stop a repeated append; it records it.

2. Run **Cell 05 · List the Delta folders**

```python
show_files(f"{root}/delta")
print("--- _delta_log ---")
show_files(f"{root}/delta/_delta_log")
```

**Expected:** two `.parquet` data files and a `_delta_log` folder. In the log, `00000000000000000000.json` is version 0 and `00000000000000000001.json` is version 1. Other files in the log folder are helpers.

3. Run **Cell 06 · Read what each version added**

```python
for version in [0, 1]:
    log = spark.read.json(f"{root}/delta/_delta_log/{version:020d}.json")
    path = log.where("add IS NOT NULL").select("add.path").first()[0]
    print("version", version, "added", path)
```

**Expected:** a different file name for each version. You now know exactly which file the second write added.

4. Run **Cell 07 · Read version 0**

```python
print(spark.read.format("delta").option("versionAsOf", 0).load(f"{root}/delta").count())
```

**Expected:** 4, the true number of order lines.

### Step 3 — Use a Delta table

**Work in** · Notebook · **Cells 08–10**

In daily work you don't manage folders. You create a **table**, and Unity Catalog decides where its files live. A table is Delta unless you say otherwise.

Cell 08 repeats the two writes on a managed table. Look for the four original rows and four more on the retry in the history.

1. Run **Cell 08 · Create a Delta table**

```python
table = "lab_0401.tg117_0401.orders"
orders.write.mode("overwrite").saveAsTable(table)
orders.write.mode("append").saveAsTable(table)
```

2. Run **Cell 09 · Show the table format**

```python
display(spark.sql("DESCRIBE DETAIL lab_0401.tg117_0401.orders").select("format", "numFiles", "sizeInBytes"))
```

**Expected:** `format` is `delta`. The file count and size can differ between workspaces.

3. Run **Cell 10 · Show the table history**

```sql
DESCRIBE HISTORY lab_0401.tg117_0401.orders;
```

**Expected:** version 0 creates the table and version 1 is the append. The `operationMetrics` column shows 4 rows written by each. Databricks may add maintenance versions of its own later.

**Check your result.**

| Question | Parquet folder | Delta |
|---|---|---|
| Which write added the extra rows? | Unknown | Version 1 |
| Read the state before it? | No | `versionAsOf` 0 |

<details>
<summary><b>Restart the lab</b></summary>

Run this cell, then start again at Step 1.

**Cell 11 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS lab_0401.tg117_0401 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>Checkpoints in the log</b></summary>

A Delta **checkpoint** in `_delta_log` summarizes the table metadata and file references up to a version. Readers start there and apply newer log entries. This avoids reading thousands of old log files.

Databricks decides when to write a checkpoint.

This checkpoint is different from a streaming checkpoint, which records how far a stream has read.

</details>

<details>
<summary><b>Why a failed write leaves no partial data</b></summary>

Data files are written first. They count only when the log entry that names them is written. If a job fails before that, the files stay unused and readers never see them.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. What does `_delta_log` record?
2. Why did the Parquet read return 8?
3. Which option reads an earlier version of a Delta folder?

</details>

<details>
<summary><b>Is Delta a different file format from Parquet?</b></summary>

The data files are Parquet. Delta is the set of rules and the log around them.

</details>

<details>
<summary><b>Should I keep Delta tables in volumes?</b></summary>

No. This lab uses a volume only so that you can look at the files. Use Unity Catalog tables for tabular data.

</details>

## References

- [Delta Lake on Databricks](https://docs.databricks.com/aws/en/delta/)
- [Table history](https://docs.databricks.com/aws/en/delta/history)
- [Volumes](https://docs.databricks.com/aws/en/volumes/)

---

[Course map](../../../README.md) · **Next** · [04.02 — ACID and CRUD operations](../02_acid_and_crud/lesson.md)
