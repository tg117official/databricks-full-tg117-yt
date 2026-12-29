# 11.01 — File management

**Free Edition**

## Twenty tiny files for twenty orders

A job appends one order at a time. After 20 orders the table has 20 files, and every query opens all of them to read 20 rows. How do you keep a table's files few and well sized?

| Orders | Writes | Data files |
|---:|---:|---:|
| 20 | 20 | 20 |

## The big picture

Each write adds at least one file. Opening a file has a cost, whatever its size. Too many small files is the **small files problem**. **Compaction** rewrites small files into larger ones; on Delta the command is `OPTIMIZE`.

```mermaid
flowchart LR
    S["Many small files"] -->|"OPTIMIZE"| L["Fewer, larger files"]
```

| Feature | When it acts |
|---|---|
| `OPTIMIZE` | When you or a schedule run it |
| **Optimized writes** | While writing, so fewer small files are created |
| **Auto compaction** | Right after a write, when small files pile up |
| **Predictive optimization** | Databricks runs maintenance on managed tables for you |

The file count for each write depends on the data and the compute. `OPTIMIZE` leaves the old files in storage until `VACUUM` removes them.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

---

## Exercise

### Step 1 — Create small files

**Work in** · Notebook · **Cells 01–03**

You insert 20 rows one at a time. The table turns off automatic compaction, so that you can see the problem.

1. Run **Cell 01**. It creates the empty table.

**Cell 01 · Create the table**

```sql
CREATE SCHEMA IF NOT EXISTS workspace.tg117_1101;

CREATE OR REPLACE TABLE workspace.tg117_1101.orders (order_id INT, amount INT)
TBLPROPERTIES (delta.autoOptimize.autoCompact = false, delta.autoOptimize.optimizeWrite = false);
```

2. Run **Cell 02**. It writes 20 rows in 20 separate writes. It takes a minute or two.

**Cell 02 · Append one row at a time**

```python
for i in range(1, 21):
    spark.sql(f"INSERT INTO workspace.tg117_1101.orders VALUES ({i}, {i * 100})")
```

3. Run **Cell 03**. It shows the file count and size.

**Cell 03 · Count the files**

```python
def show_files():
    display(spark.sql("DESCRIBE DETAIL workspace.tg117_1101.orders").select("numFiles", "sizeInBytes"))

show_files()
```

**Expected:** `numFiles` is 20.

### Step 2 — Compact the files

**Work in** · Notebook · **Cells 04–07**

Predict: will the row count change?

1. Run **Cell 04**. It compacts the table.

**Cell 04 · Run OPTIMIZE**

```sql
OPTIMIZE workspace.tg117_1101.orders;
```

**Expected:** metrics showing 20 files removed and 1 added.

2. Run **Cell 05**.

**Cell 05 · Count the files again**

```python
show_files()
```

**Expected:** `numFiles` is 1, and `sizeInBytes` is much smaller, because each tiny file carried its own overhead.

3. Run **Cell 06**. It checks the data.

**Cell 06 · Check the rows**

```sql
SELECT COUNT(*) AS rows, SUM(amount) AS total FROM workspace.tg117_1101.orders;
```

**Expected:** 20 rows, total 21000. Compaction changes files, not data.

4. Run **Cell 07**.

**Cell 07 · Show the history**

```sql
DESCRIBE HISTORY workspace.tg117_1101.orders;
```

**Expected:** an `OPTIMIZE` version at the top.

**Check your result.**

| | Before | After |
|---|---:|---:|
| Files | 20 | 1 |
| Rows | 20 | 20 |

The 20 old files remain until `VACUUM` removes them, so storage does not shrink at once.

<details>
<summary><b>Restart the lab</b></summary>

Run this cell, then start again at Step 1.

**Cell 08 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS workspace.tg117_1101 CASCADE")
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

## Check your understanding

1. Why are many small files slow?
2. What did `OPTIMIZE` change and what did it keep?
3. Why does storage not shrink right after compaction?

## FAQ

<details>
<summary><b>Is OPTIMIZE safe while queries are running?</b></summary>

Yes. It writes new files and commits a new version. Running queries keep reading the old files.

</details>

## References

- [OPTIMIZE](https://docs.databricks.com/aws/en/delta/optimize)
- [Control data file size](https://docs.databricks.com/aws/en/delta/tune-file-size)
- [Predictive optimization](https://docs.databricks.com/aws/en/optimizations/predictive-optimization)
