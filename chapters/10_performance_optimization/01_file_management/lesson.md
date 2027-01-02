# 10.01 — File management

**Free Edition**

## Why small files slow down a read

A **Delta table** keeps its rows in data files. Its **transaction log** tells Databricks which files belong to the current version of the table. These are the **active files**.

Imagine 20 orders arrive one at a time. If each write creates a file, a query that needs all 20 orders has to open 20 files. Opening and checking a file takes time, even when it contains just one row.

```mermaid
flowchart LR
    Q["Query"] --> L["Delta log"]
    L --> F["Open active files"]
    F --> R["Read rows"]
    style F fill:#ffedc2,stroke:#9b6818,color:#563800
```

**Compaction** combines small files into larger ones. The Delta command `OPTIMIZE` can do this without changing the rows.

![Example of compaction. Twenty orders worth 21,000 move from 20 active files into one.](assets/file-layout.svg)

The picture shows one possible result. The actual file count depends on the data and how Databricks writes it.

## When does Databricks combine files?

```mermaid
flowchart TD
    A["New rows"] --> B["Optimized writes<br/>Group rows before writing"]
    B --> C["Write files"]
    C --> D["Auto compaction<br/>Combine small files after a write"]
    C --> E["OPTIMIZE<br/>Reorganize existing files"]
    F["Predictive optimization"] -->|Can start| E
    style C fill:#e2edfa,stroke:#37648a,color:#12344b
```

| Feature | What it does |
|---|---|
| Optimized writes | Tries to create fewer small files in the first place |
| Auto compaction | Checks for enough small files to combine after a write |
| `OPTIMIZE` | Rewrites files when you run the command or schedule it |
| Predictive optimization | Chooses when to run maintenance on supported Unity Catalog managed tables |

The lab uses 20 separate writes to make small files easy to see. In everyday work, write rows in batches.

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

You insert 20 rows one at a time. The table settings ask Databricks to turn off optimized writes and auto compaction. Managed tables can still receive automatic maintenance.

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

Write down `numFiles` and `sizeInBytes`. With one file per write you may see **20 files**. If you see fewer, use your actual count.

Before running `OPTIMIZE`, copy the SQL from **Cell 06** below and run it once. The 20 amounts are 100, 200, …, 2,000. They add up to **21,000**.

### Step 2 — Compact the files

**Work in** · Notebook · **Cells 04–07**

If two files become one, how many orders should you still have?

1. Run **Cell 04 · Run OPTIMIZE**

```sql
OPTIMIZE lab_1001.tg117_1001.orders;
```

**Expected** · Look for the files removed and added. For example, replacing 20 small files with one larger file removes 20 and adds 1. If the layout is already compact, the command may leave it alone.

2. Run **Cell 05 · Count the files again**

```python
show_files()
```

Compare `numFiles` with your first result. If files were combined, the count falls. The active data size can also change because each file carries some overhead.

3. Run **Cell 06 · Check the rows**

```sql
SELECT COUNT(*) AS rows, SUM(amount) AS total FROM lab_1001.tg117_1001.orders;
```

**Expected** · 20 rows and a total of 21,000, just as before.

4. Run **Cell 07 · Show the history**

```sql
DESCRIBE HISTORY lab_1001.tg117_1001.orders;
```

Look for a recent `OPTIMIZE` entry if files were rewritten. Open its operation metrics to compare files added and removed.

**Check your result**

| | Before | After |
|---|---:|---:|
| Active files, example | 20 | 1 |
| Rows | 20 | 20 |
| Total amount | 21,000 | 21,000 |

Old files can stay in storage after a rewrite. `VACUUM` can remove them once the retention period has passed. The active file count and the total storage used can change at different times.

<details>
<summary><b>Restart the lab</b></summary>

This removes everything in the practice schema. Check that it contains only this lab, then run the cell and start again at Step 1.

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

Running `OPTIMIZE` after every write can waste compute. Databricks tunes file sizes for managed tables. Check the layout and query history before scheduling extra work.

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
