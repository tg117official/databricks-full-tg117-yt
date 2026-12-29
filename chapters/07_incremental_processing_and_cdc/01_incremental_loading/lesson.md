# 07.01 — Incremental loading

**Free Edition**

## Reloading a year to add one day

The orders source has 3 rows on Monday and gets 2 more on Tuesday. A full load reads all 5 again, and in a year it would read millions of rows to add a few. How do you load only what is new, and load it once?

| Tuesday's run | Rows read | Rows that are new |
|---|---:|---:|
| Full load | 5 | 2 |
| Incremental load | 2 | 2 |

## The big picture

A **full load** copies everything each time. An **incremental load** copies only new or changed rows. A **high-water mark**, or watermark, is the largest value already loaded, such as the latest `updated_at`.

```mermaid
flowchart LR
    R["Read the watermark"] --> S["Source rows after it"] --> W["Write to target"] --> U["Save the new watermark"]
```

| Data | One row represents | Why it exists |
|---|---|---|
| `source_orders` | One order in the source system | Input |
| `orders` | One loaded order | Output |
| `watermark` | One table being loaded | Remembers where to continue |

The simple watermark works when `updated_at` only increases and one run happens at a time. It misses rows saved late with an older time, and rows that were deleted.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

---

## Exercise

### Step 1 — Create the source and the target

**Work in** · Notebook · **Cell 01**

Monday's source has 3 orders. The target is empty, and the watermark starts far in the past so that the first run takes everything.

1. Run **Cell 01**. It creates the three tables.

**Cell 01 · Create the tables**

```sql
CREATE SCHEMA IF NOT EXISTS workspace.tg117_0701;

CREATE OR REPLACE TABLE workspace.tg117_0701.source_orders AS
SELECT * FROM VALUES
  ('O1', 1000, TIMESTAMP'2026-12-01 09:00:00'),
  ('O2', 2000, TIMESTAMP'2026-12-01 10:00:00'),
  ('O3', 3000, TIMESTAMP'2026-12-01 11:00:00')
AS t(order_id, amount, updated_at);

CREATE OR REPLACE TABLE workspace.tg117_0701.orders (order_id STRING, amount INT, updated_at TIMESTAMP);

CREATE OR REPLACE TABLE workspace.tg117_0701.watermark AS
SELECT 'orders' AS table_name, TIMESTAMP'1900-01-01 00:00:00' AS last_value;
```

### Step 2 — Load the first batch

**Work in** · Notebook · **Cells 02–04**

A run has three parts: read rows after the watermark, merge them, then move the watermark. You write the run once as a function.

1. Run **Cell 02**. It defines the load.

**Cell 02 · Define the incremental load**

```python
from pyspark.sql import functions as F

def load_orders():
    spark.sql("""
        CREATE OR REPLACE TABLE workspace.tg117_0701.batch AS
        SELECT * FROM workspace.tg117_0701.source_orders
        WHERE updated_at > (SELECT last_value FROM workspace.tg117_0701.watermark WHERE table_name = 'orders')
    """)
    batch = spark.table("workspace.tg117_0701.batch")
    rows = batch.count()
    spark.sql("""
        MERGE INTO workspace.tg117_0701.orders t
        USING workspace.tg117_0701.batch s ON t.order_id = s.order_id
        WHEN MATCHED THEN UPDATE SET *
        WHEN NOT MATCHED THEN INSERT *
    """)
    if rows:
        high = batch.agg(F.max("updated_at").cast("string")).first()[0]
        spark.sql(f"UPDATE workspace.tg117_0701.watermark SET last_value = TIMESTAMP'{high}' WHERE table_name = 'orders'")
    print("rows read:", rows, "| target rows:", spark.table("workspace.tg117_0701.orders").count())
```

The function saves the batch as a table first, so the merge and the new watermark use exactly the same rows even if the source changes during the run.

2. Run **Cell 03**. This is Monday's run.

**Cell 03 · Run the load**

```python
load_orders()
```

**Expected:** `rows read: 3 | target rows: 3`.

3. Run **Cell 04**. It shows the watermark.

**Cell 04 · Show the watermark**

```sql
SELECT * FROM workspace.tg117_0701.watermark;
```

**Expected:** `last_value` is 1 December, 11:00.

### Step 3 — Load only the new rows

**Work in** · Notebook · **Cells 05–07**

Tuesday's source gets 2 changes: order `O2` changes to 2500, and `O4` is new. Predict how many rows the next run reads.

1. Run **Cell 05**. It changes the source.

**Cell 05 · Change the source**

```sql
UPDATE workspace.tg117_0701.source_orders
SET amount = 2500, updated_at = TIMESTAMP'2026-12-02 09:00:00' WHERE order_id = 'O2';

INSERT INTO workspace.tg117_0701.source_orders VALUES ('O4', 4000, TIMESTAMP'2026-12-02 10:00:00');
```

2. Run **Cell 06**. This is Tuesday's run.

**Cell 06 · Run the load again**

```python
load_orders()
```

**Expected:** `rows read: 2 | target rows: 4`.

| Order | Before | After |
|---|---|---|
| `O2` | 2000 | 2500 |
| `O4` | Not present | 4000 |

3. Run **Cell 07**. It runs again with no change in the source.

**Cell 07 · Run with nothing new**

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
spark.sql("DROP SCHEMA IF EXISTS workspace.tg117_0701 CASCADE")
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

## Check your understanding

1. What does the watermark hold?
2. Why does the watermark move after the merge, not before?
3. Which kind of change does this method miss?

## FAQ

<details>
<summary><b>Is this the same as the watermark in streaming?</b></summary>

No. A streaming watermark says how late an event may arrive before Spark stops waiting. Chapter 08 introduces it.

</details>

## References

- [Upsert with MERGE](https://docs.databricks.com/aws/en/delta/merge)
- [Incremental processing with streaming tables](https://docs.databricks.com/aws/en/ldp/streaming-tables)
