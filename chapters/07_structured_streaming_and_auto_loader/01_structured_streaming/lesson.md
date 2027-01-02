# 07.01 — Structured Streaming fundamentals

**Free Edition**

## What is Structured Streaming?

New orders keep arriving in a table. You want each run to process only the ones it hasn’t seen.

**Structured Streaming** is Spark’s way of processing data that keeps arriving. You write it much like ordinary DataFrame code, and Spark keeps track of how far it has read.

| Term | Meaning | In this lesson |
|---|---|---|
| Source | Where the data comes from | A Delta table that grows |
| Sink | Where the results go | The `large_orders` table |
| Checkpoint | The saved record of progress | A folder in a volume |
| Trigger | When the work runs | `availableNow` |

## How does a stream know where to resume?

It reads the **checkpoint**. The stream here keeps orders of **1,000 or more**.

| Run | Orders in the source | New input | Pass the filter | Orders in the target |
|---|---:|---|---|---:|
| First | 3 | O1, O2, O3 | O1, O3 | 2 |
| Second | 5 | O4, O5 | **O4** | **3** |

```mermaid
flowchart TD
    C["Checkpoint · first 3 processed"] --> N["Next run · 2 new orders"]
    N --> A["O4 · 2,500"]
    N --> B["O5 · 300"]
    A --> D["Append to large_orders"]
    B --> E["Below 1,000 · skip"]
```

A regular batch job ends when its work is done. A streaming query can stop and later resume from its checkpoint.

## What else does Spark need to remember?

That depends on the question you ask.

| Query | Example | What Spark remembers |
|---|---|---|
| **Stateless** | Is this order 1,000 or more? | Only its progress. Each row is judged on its own |
| **Stateful** | What is the total for each city? | Its progress and the earlier total. Delhi goes from 800 to 1,000 |

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

Free Edition uses serverless compute, where streams use the `availableNow` trigger: process everything that is waiting, then stop.

Create `lab_0701` in Catalog Explorer before running the first cell. Reserve `tg117_0701` inside it for this exercise.

<details>
<summary><b>Create the lab_0701 catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_0701` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_0701`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

## Exercise

### Step 1 — Create a growing source

**Work in** · Notebook · **Cell 01**

The source starts with 3 orders. You create a volume to hold checkpoints.

1. Run **Cell 01 · Create the source**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS lab_0701.tg117_0701")
spark.sql("CREATE VOLUME IF NOT EXISTS lab_0701.tg117_0701.checkpoints")
spark.sql("CREATE OR REPLACE TABLE lab_0701.tg117_0701.source (order_id STRING, city STRING, amount INT)")
spark.sql("INSERT INTO lab_0701.tg117_0701.source VALUES ('O1','Pune',1500), ('O2','Delhi',500), ('O3','Pune',9000)")
```

### Step 2 — Stream new rows into a target

**Work in** · Notebook · **Cells 02–05**

A stream uses `readStream` and `writeStream` where a batch uses `read` and `write`. This one keeps orders of 1,000 or more, so 2 of the first 3 qualify.

1. Run **Cell 02 · Define the stream**

```python
def load_large_orders():
    (spark.readStream.table("lab_0701.tg117_0701.source")
        .where("amount >= 1000")
        .writeStream
        .outputMode("append")
        .option("checkpointLocation", "/Volumes/lab_0701/tg117_0701/checkpoints/large_orders")
        .trigger(availableNow=True)
        .toTable("lab_0701.tg117_0701.large_orders")
        .awaitTermination())
    print(spark.table("lab_0701.tg117_0701.large_orders").count())
```

2. Run **Cell 03 · Run the stream**

```python
load_large_orders()
```

**Expected:** 2, orders `O1` and `O3`.

3. Run **Cell 04**. It adds 2 orders, one large and one small.

**Cell 04 · Add new orders**

```sql
INSERT INTO lab_0701.tg117_0701.source VALUES ('O4','Mumbai',2500), ('O5','Delhi',300);
```

4. Run **Cell 05 · Run the stream again**

```python
load_large_orders()
```

**Expected:** 3. Only the 2 new rows were read, and `O4` qualified. No row was added twice.

### Step 3 — Keep a running total

**Work in** · Notebook · **Cells 06–08**

The first stream only added rows. A total by city changes rows that are already there, so it needs a different **output mode**, the setting for what gets written.

| Output mode | What is written each time | Typical use |
|---|---|---|
| `append` | New result rows only | Filtering and loading |
| `complete` | The whole result | Small aggregations |
| `update` | Rows that changed | Aggregations to sinks that can update |

1. Run **Cell 06 · Define the running total**

```python
from pyspark.sql import functions as F

def load_city_totals():
    (spark.readStream.table("lab_0701.tg117_0701.source")
        .groupBy("city")
        .agg(F.sum("amount").alias("total"))
        .writeStream
        .outputMode("complete")
        .option("checkpointLocation", "/Volumes/lab_0701/tg117_0701/checkpoints/city_totals")
        .trigger(availableNow=True)
        .toTable("lab_0701.tg117_0701.city_totals")
        .awaitTermination())
    display(spark.table("lab_0701.tg117_0701.city_totals").orderBy("city"))
```

2. Run **Cell 07 · Run the running total**

```python
load_city_totals()
```

**Expected:** Delhi 800, Mumbai 2500, Pune 10500.

3. Run **Cell 08 · Add an order and update the total**

```python
spark.sql("INSERT INTO lab_0701.tg117_0701.source VALUES ('O6','Delhi',200)")
load_city_totals()
```

**Expected:** Delhi becomes 1000. The stream kept the earlier sum and added only the new order.

<details>
<summary><b>Restart the lab</b></summary>

Run this cell, then start again at Step 1. It removes the checkpoints too. A checkpoint without its target table would skip rows that were already read.

**Cell 09 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS lab_0701.tg117_0701 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>Event time and watermarks</b></summary>

An order can arrive minutes after it happened. **Event time** is when it happened. When you aggregate by time window, a **watermark** tells Spark how long to wait for late events before it finalizes a window.

```text
(events.withWatermark("event_ts", "10 minutes")
    .groupBy(F.window("event_ts", "5 minutes"))
    .agg(F.sum("amount")))
```

Without a watermark, the state for old windows can keep growing.

</details>

<details>
<summary><b>Triggers on other compute</b></summary>

On classic compute a stream can also run continuously or every fixed interval. Lakeflow pipelines have their own continuous mode.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. What does the checkpoint store?
2. Why can't the city total use `append` here?
3. What does `availableNow` do?

</details>

<details>
<summary><b>If the stream stops after each run, why call it streaming?</b></summary>

It still processes data incrementally and remembers its progress. You schedule it as often as you need fresh data.

</details>

## References

- [Structured Streaming](https://docs.databricks.com/aws/en/structured-streaming/)
- [Serverless streaming](https://docs.databricks.com/aws/en/compute/serverless/streaming)
- [Watermarks](https://docs.databricks.com/aws/en/structured-streaming/watermarks)

---

[Course map](../../../README.md) · **Next** · [07.02 — Auto Loader](../02_auto_loader/lesson.md)
