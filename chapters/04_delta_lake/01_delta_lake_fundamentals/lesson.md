# 04.01 — Delta Lake fundamentals

**Free Edition**

## The load ran twice, and nothing says when

A job appended the same 4 order lines twice to a Parquet folder. A report now counts 8 lines, and the files carry no record of which write added which. How do you store data so that every change is recorded and the true state is always known?

| Writes to the folder | Order lines the report counts |
|---|---:|
| First write | 4 |
| Accidental second write | 8 |

## The big picture

**Parquet** is a column-based file format. **Delta Lake** stores the same Parquet files and adds a **transaction log**: a folder named `_delta_log` with one numbered file for each change. Each change creates a new **table version**.

```mermaid
flowchart LR
    W["Write"] --> P["New Parquet files"]
    P --> L["New entry in _delta_log"]
    L --> R["Readers follow the log to find the files"]
```

| | Parquet folder | Delta table |
|---|---|---|
| Data files | Parquet | Parquet |
| Which files are current | Whatever is in the folder | What the log says |
| Record of changes | None | One log entry per version |
| `UPDATE` and `DELETE` | No | Yes |

You write both formats, look at the files, and then use the same features on a table.

Each log entry lists the data files it **adds** and the files it **removes**:

| Version | Log entry says | Current files |
|---|---|---|
| 0 | Add file A | A |
| 1 | Add file B | A, B |
| 2 | Remove A, add C | B, C |

A removed file stays in storage for a while, so older versions can still be read. This log is not the same as a streaming **checkpoint**, which records how far a stream has read (Chapter 08).

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the schema and the volume. For a cell marked SQL, switch the cell language to **SQL**.

---

## Exercise

### Step 1 — Approach 1: write plain Parquet

**Work in** · Notebook · **Cells 01–03**

You keep the files in a **volume**, a governed folder in Unity Catalog, so that you can list them. The data is 4 order lines. You write them once and then again, as a job that was retried would.

1. Run **Cell 01**. It creates the schema and the volume, and clears old lab files.

**Cell 01 · Create the lab schema and volume**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.tg117_0401")
spark.sql("CREATE VOLUME IF NOT EXISTS workspace.tg117_0401.files")
root = "/Volumes/workspace/tg117_0401/files"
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

3. Run **Cell 03**. It lists the folder.

**Cell 03 · List the Parquet folder**

```python
def show_files(path):
    for name in sorted(f.name for f in dbutils.fs.ls(path)):
        print(name)

show_files(f"{root}/parquet")
```

**Expected:** two data files ending in `.parquet`, plus marker files. A reader takes every data file it finds. Nothing says which one is the accident.

### Step 2 — Approach 2: write Delta and read the log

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

2. Run **Cell 05**. It lists the table folder and the log folder.

**Cell 05 · List the Delta folders**

```python
show_files(f"{root}/delta")
print("--- _delta_log ---")
show_files(f"{root}/delta/_delta_log")
```

**Expected:** two `.parquet` data files and a `_delta_log` folder. In the log, `00000000000000000000.json` is version 0 and `00000000000000000001.json` is version 1. Other files in the log folder are helpers.

3. Run **Cell 06**. It shows the data file that each version added.

**Cell 06 · Read what each version added**

```python
for version in [0, 1]:
    log = spark.read.json(f"{root}/delta/_delta_log/{version:020d}.json")
    path = log.where("add IS NOT NULL").select("add.path").first()[0]
    print("version", version, "added", path)
```

**Expected:** a different file name for each version. You now know exactly which file the second write added.

4. Run **Cell 07**. It reads the table as it was before the second write.

**Cell 07 · Read version 0**

```python
print(spark.read.format("delta").option("versionAsOf", 0).load(f"{root}/delta").count())
```

**Expected:** 4, the true number of order lines.

### Step 3 — Use a Delta table

**Work in** · Notebook · **Cells 08–10**

In daily work you don't manage folders. You create a **table**, and Unity Catalog decides where its files live. A table is Delta unless you say otherwise.

1. Run **Cell 08**. It creates a table from the 4 lines and appends them again.

**Cell 08 · Create a Delta table**

```python
table = "workspace.tg117_0401.orders"
orders.write.mode("overwrite").saveAsTable(table)
orders.write.mode("append").saveAsTable(table)
```

2. Run **Cell 09**. It shows the table format.

**Cell 09 · Show the table format**

```python
display(spark.sql("DESCRIBE DETAIL workspace.tg117_0401.orders").select("format", "numFiles", "sizeInBytes"))
```

**Expected:** `format` is `delta`. The file count and size can differ between workspaces.

3. Run **Cell 10**. It lists the versions.

**Cell 10 · Show the table history**

```sql
DESCRIBE HISTORY workspace.tg117_0401.orders;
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
spark.sql("DROP SCHEMA IF EXISTS workspace.tg117_0401 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>Checkpoints in the log</b></summary>

Reading thousands of small log files would be slow. From time to time Delta writes a **checkpoint**, a Parquet file in `_delta_log` that holds the whole table state up to that version. A reader starts at the latest checkpoint and reads only the newer log files. Databricks decides how often to write one.

This checkpoint is different from a streaming checkpoint, which records how far a stream has read.

</details>

<details>
<summary><b>Why a failed write leaves no partial data</b></summary>

Data files are written first. They count only when the log entry that names them is written. If a job fails before that, the files stay unused and readers never see them.

</details>

## Check your understanding

1. What does `_delta_log` record?
2. Why did the Parquet read return 8?
3. Which option reads an earlier version of a Delta folder?

## FAQ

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
