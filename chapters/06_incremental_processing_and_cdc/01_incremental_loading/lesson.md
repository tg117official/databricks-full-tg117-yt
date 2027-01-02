# 06.01 — Incremental loading

**Free Edition**

## What is incremental loading?

A source table has three orders today. Tomorrow one of them changes and a new one arrives. Do you need to copy everything again?

A **full load** reads every row each time. An **incremental load** reads only what is new or changed since the last successful run.

| Term | Meaning | In this lesson |
|---|---|---|
| `updated_at` | When a source row was last changed | A column on each order |
| High-water mark | The latest `updated_at` you have loaded | Saved in the `watermark` table |
| `MERGE` | Update rows that match and insert new ones | Applies the selected rows |

Read the **watermark** as a bookmark. The next run takes only the rows changed after it.

| Run | Source rows | Rows selected | Target rows | Saved watermark |
|---|---:|---|---:|---|
| 1 Dec | 3 | O1, O2, O3 | 3 | 1 Dec 11:00 |
| 2 Dec | 4 | O2, O4 | **4** | 2 Dec 10:00 |
| Retry | 4 | None | **4** | 2 Dec 10:00 |

## When is it safe to move the watermark?

Only after the new rows are saved. If the `MERGE` fails, keep the old mark so the next run picks up those rows again.

```mermaid
flowchart TD
    R["After 1 Dec 11:00 · O2 and O4"] --> M{"MERGE succeeds?"}
    M -->|Yes| S["Save 2 Dec 10:00"]
    M -->|No| K["Keep 1 Dec 11:00"]
```

This simple design keeps one mark per source table and assumes one run at a time, with timestamps that keep increasing. It can miss a late row with an old time, or a deleted row.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

Create `lab_0601` in Catalog Explorer before running the first cell. Reserve `tg117_0601` inside it for this exercise.

<details>
<summary><b>Create the lab_0601 catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_0601` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_0601`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

## Exercise

### Step 1 — Create the source and the target

**Work in** · Notebook · **Cell 01**

The source on 1 December has 3 orders. The target is empty, and the watermark starts far in the past so that the first run takes everything.

1. Run **Cell 01 · Create the tables**

```sql
CREATE SCHEMA IF NOT EXISTS lab_0601.tg117_0601;

CREATE OR REPLACE TABLE lab_0601.tg117_0601.source_orders AS
SELECT * FROM VALUES
  ('O1', 1000, TIMESTAMP'2026-12-01 09:00:00'),
  ('O2', 2000, TIMESTAMP'2026-12-01 10:00:00'),
  ('O3', 3000, TIMESTAMP'2026-12-01 11:00:00')
AS t(order_id, amount, updated_at);

CREATE OR REPLACE TABLE lab_0601.tg117_0601.orders (order_id STRING, amount INT, updated_at TIMESTAMP);

CREATE OR REPLACE TABLE lab_0601.tg117_0601.watermark AS
SELECT 'orders' AS table_name, TIMESTAMP'1900-01-01 00:00:00' AS last_value;
```

### Step 2 — Load the first batch

**Work in** · Notebook · **Cells 02–04**

Each run does three things. It reads the rows changed after the watermark, merges them and then moves the watermark. You write these steps once as a function.

1. Run **Cell 02 · Define the incremental load**

```python
from pyspark.sql import functions as F

def load_orders():
    spark.sql("""
        CREATE OR REPLACE TABLE lab_0601.tg117_0601.batch AS
        SELECT * FROM lab_0601.tg117_0601.source_orders
        WHERE updated_at > (SELECT last_value FROM lab_0601.tg117_0601.watermark WHERE table_name = 'orders')
    """)
    batch = spark.table("lab_0601.tg117_0601.batch")
    rows = batch.count()
    spark.sql("""
        MERGE INTO lab_0601.tg117_0601.orders t
        USING lab_0601.tg117_0601.batch s ON t.order_id = s.order_id
        WHEN MATCHED THEN UPDATE SET *
        WHEN NOT MATCHED THEN INSERT *
    """)
    if rows:
        high = batch.agg(F.max("updated_at").cast("string")).first()[0]
        spark.sql(f"UPDATE lab_0601.tg117_0601.watermark SET last_value = TIMESTAMP'{high}' WHERE table_name = 'orders'")
    print("rows read:", rows, "| target rows:", spark.table("lab_0601.tg117_0601.orders").count())
```

The function saves the batch as a table first, so the merge and the new watermark use exactly the same rows even if the source changes during the run.

2. Run **Cell 03**. This is the 1 December load.

**Cell 03 · Run the load**

```python
load_orders()
```

**Expected:** `rows read: 3 | target rows: 3`.

3. Run **Cell 04 · Show the watermark**

```sql
SELECT * FROM lab_0601.tg117_0601.watermark;
```

**Expected:** `last_value` is 1 December, 11:00.

### Step 3 — Load only the new rows

**Work in** · Notebook · **Cells 05–07**

On 2 December, `O2` changes to 2,500 and `O4` arrives. How many rows will the load read, and how many will it add?

1. Run **Cell 05 · Change the source**

```sql
UPDATE lab_0601.tg117_0601.source_orders
SET amount = 2500, updated_at = TIMESTAMP'2026-12-02 09:00:00' WHERE order_id = 'O2';

INSERT INTO lab_0601.tg117_0601.source_orders VALUES ('O4', 4000, TIMESTAMP'2026-12-02 10:00:00');
```

2. Run **Cell 06**. This is the 2 December load.

**Cell 06 · Run the load again**

```python
load_orders()
```

**Expected:** `rows read: 2 | target rows: 4`.

| Order | Before | After |
|---|---|---|
| `O2` | 2000 | 2500 |
| `O4` | Not present | 4000 |

3. Run **Cell 07 · Run with nothing new**

```python
load_orders()
```

**Expected:** `rows read: 0 | target rows: 4`.

The watermark moves only after the merge succeeds. If a run fails in between, the next run reads the same rows again, and the merge makes that safe.

<details>
<summary><b>Restart the lab</b></summary>

Run **Cell 01** again. To remove everything, run this cell.

**Cell 08 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS lab_0601.tg117_0601 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>Late rows and an overlap window</b></summary>

A row can be saved in the source after the run, but carry an older `updated_at`. A strict `>` never reads it. Many pipelines subtract an **overlap window**, such as 10 minutes, from the watermark, read some rows twice, and let `MERGE` remove the effect.

</details>

<details>
<summary><b>What a watermark cannot see</b></summary>

A deleted row has no new `updated_at`, because the row is gone. Use soft-delete flags or change data capture, shown in the next topic.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. What does the watermark hold?
2. Why does the watermark move after the merge, not before?
3. Which kind of change does this method miss?

</details>

<details>
<summary><b>Is this the same as the watermark in streaming?</b></summary>

No. A streaming watermark says how late an event may arrive before Spark stops waiting.

</details>

## References

- [Upsert with MERGE](https://docs.databricks.com/aws/en/delta/merge)
- [Incremental processing with streaming tables](https://docs.databricks.com/aws/en/ldp/streaming-tables)

---

[Course map](../../../README.md) · **Next** · [06.02 — Change Data Capture](../02_change_data_capture/lesson.md)
