# 10.01 — File management

**Free Edition**

## Why does the number of files matter?

A full scan has to open every file it reads. With one small write per row, a Delta table can end up with many tiny files. Can you reduce the file count and keep all 20 rows?

**Compaction** combines small files into larger ones. On Delta tables, `OPTIMIZE` changes which files the table reads.

![Each of 20 files holds one order. OPTIMIZE combines the 20 orders into one active file. The total stays 21,000.](assets/file-layout.svg)

The file counts are the expected layout for this lab. The exact number of files can vary with compute and data size.

| Feature | When it helps |
|---|---|
| Optimized writes | While writing, to avoid creating many small files |
| Auto compaction | After a write, when small files accumulate |
| `OPTIMIZE` | When you run it manually or on a schedule |
| Predictive optimization | Databricks handles maintenance on supported managed tables |

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the table. **Cell 02** adds the orders. For a cell marked SQL, switch the cell language to **SQL**.

Create `lab_1001` in Catalog Explorer before running the first cell. Reserve `tg117_1001` inside it for this exercise.

<details>
<summary><b>Create the lab_1001 catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_1001` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_1001`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

## Exercise

### Step 1 — Create small files

**Work in** · Notebook · **Cells 01–03**

You insert 20 rows one at a time. The table turns off automatic compaction, so that you can see the problem.

1. Run **Cell 01 · Create the table**

```sql
CREATE SCHEMA IF NOT EXISTS lab_1001.tg117_1001;

CREATE OR REPLACE TABLE lab_1001.tg117_1001.orders (order_id INT, amount INT)
TBLPROPERTIES (delta.autoOptimize.autoCompact = false, delta.autoOptimize.optimizeWrite = false);
```

2. Run **Cell 02**. It writes 20 rows in 20 separate writes. It takes a minute or two.

**Cell 02 · Append one row at a time**

```python
for i in range(1, 21):
    spark.sql(f"INSERT INTO lab_1001.tg117_1001.orders VALUES ({i}, {i * 100})")
```

3. Run **Cell 03 · Count the files**

```python
def show_files():
    display(spark.sql("DESCRIBE DETAIL lab_1001.tg117_1001.orders").select("numFiles", "sizeInBytes"))

show_files()
```

**Expected:** `numFiles` is 20.

### Step 2 — Compact the files

**Work in** · Notebook · **Cells 04–07**

Predict: will the row count change?

1. Run **Cell 04 · Run OPTIMIZE**

```sql
OPTIMIZE lab_1001.tg117_1001.orders;
```

**Expected:** metrics showing 20 files removed and 1 added.

2. Run **Cell 05 · Count the files again**

```python
show_files()
```

**Expected:** `numFiles` is 1, and `sizeInBytes` is much smaller, because each tiny file carried its own overhead.

3. Run **Cell 06 · Check the rows**

```sql
SELECT COUNT(*) AS rows, SUM(amount) AS total FROM lab_1001.tg117_1001.orders;
```

**Expected:** 20 rows, total 21000. The same orders now fit in fewer active files.

4. Run **Cell 07 · Show the history**

```sql
DESCRIBE HISTORY lab_1001.tg117_1001.orders;
```

**Expected:** an `OPTIMIZE` version at the top.

**Check your result.**

| | Before | After |
|---|---:|---:|
| Files | 20 | 1 |
| Rows | 20 | 20 |
| Total amount | 21,000 | 21,000 |

The 20 old files remain until `VACUUM` removes them, so storage does not shrink at once.

<details>
<summary><b>Restart the lab</b></summary>

Run this cell, then start again at Step 1.

**Cell 08 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS lab_1001.tg117_1001 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>What to do in practice</b></summary>

1. Write in reasonable batches instead of row by row.
2. Leave predictive optimization on for managed tables.
3. Where it is off, schedule `OPTIMIZE` for tables with frequent small writes.

`OPTIMIZE` uses compute, so running it after every write costs more than it saves. A common target file size is up to 1 GB, and Databricks tunes it by table size.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. Why are many small files slow?
2. What did `OPTIMIZE` change and what did it keep?
3. Why does storage not shrink right after compaction?

</details>

<details>
<summary><b>Is OPTIMIZE safe while queries are running?</b></summary>

Yes. It writes new files and commits a new version. Running queries keep reading the old files.

</details>

## References

- [OPTIMIZE](https://docs.databricks.com/aws/en/delta/optimize)
- [Control data file size](https://docs.databricks.com/aws/en/delta/tune-file-size)
- [Predictive optimization](https://docs.databricks.com/aws/en/optimizations/predictive-optimization)

---

[Course map](../../../README.md) · **Next** · [10.02 — Data layout optimization](../02_data_layout_optimization/lesson.md)
