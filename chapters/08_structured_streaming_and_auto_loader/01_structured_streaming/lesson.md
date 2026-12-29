# 08.01 — Structured Streaming fundamentals

**Free Edition**

## New orders keep arriving

A batch job reads all 3 orders, and later all 5, so it processes the first 3 again. Orders never stop arriving. How do you process each new row once without writing your own tracking?

| Run | Rows in the source | Rows a batch job reads | Rows that are new |
|---|---:|---:|---:|
| First | 3 | 3 | 3 |
| Second | 5 | 5 | 2 |

## The big picture

**Structured Streaming** treats a source as a table that keeps growing. You write the same kind of transformation as for a batch, and Spark processes new rows in **micro-batches**, small batches one after another. A **checkpoint** records how far the stream has read.

```mermaid
flowchart LR
    S["Source table"] -->|"new rows only"| Q["Streaming query"] --> T["Target table"]
    Q --- C["Checkpoint"]
```

| | Batch | Streaming |
|---|---|---|
| Reads | Everything you point it at | What arrived since last time |
| Ends | When the data is read | Depends on the trigger |
| Remembers progress | No | Yes, in the checkpoint |

| Term | Meaning |
|---|---|
| **Source** and **sink** | Where the stream reads from and writes to |
| **Trigger** | When the stream processes the waiting data |
| **Stateless** | Each row is handled alone, such as a filter |
| **Stateful** | Earlier rows are remembered, such as a running total |

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

Free Edition uses serverless compute, where streams use the `availableNow` trigger: process everything that is waiting, then stop.

---

## Exercise

### Step 1 — Create a growing source

**Work in** · Notebook · **Cell 01**

The source starts with 3 orders. You create a volume to hold checkpoints.

1. Run **Cell 01**. It creates the source table and the volume.

**Cell 01 · Create the source**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.tg117_0801")
spark.sql("CREATE VOLUME IF NOT EXISTS workspace.tg117_0801.checkpoints")
spark.sql("CREATE OR REPLACE TABLE workspace.tg117_0801.source (order_id STRING, city STRING, amount INT)")
spark.sql("INSERT INTO workspace.tg117_0801.source VALUES ('O1','Pune',1500), ('O2','Delhi',500), ('O3','Pune',9000)")
```

### Step 2 — Stream new rows into a target

**Work in** · Notebook · **Cells 02–05**

`readStream` and `writeStream` replace `read` and `write`. The query keeps orders of 1,000 or more. Of the first 3 orders, 2 qualify.

1. Run **Cell 02**. It defines the stream.

**Cell 02 · Define the stream**

```python
def load_large_orders():
    (spark.readStream.table("workspace.tg117_0801.source")
        .where("amount >= 1000")
        .writeStream
        .outputMode("append")
        .option("checkpointLocation", "/Volumes/workspace/tg117_0801/checkpoints/large_orders")
        .trigger(availableNow=True)
        .toTable("workspace.tg117_0801.large_orders")
        .awaitTermination())
    print(spark.table("workspace.tg117_0801.large_orders").count())
```

2. Run **Cell 03**.

**Cell 03 · Run the stream**

```python
load_large_orders()
```

**Expected:** 2, orders `O1` and `O3`.

3. Run **Cell 04**. It adds 2 orders, one large and one small.

**Cell 04 · Add new orders**

```sql
INSERT INTO workspace.tg117_0801.source VALUES ('O4','Mumbai',2500), ('O5','Delhi',300);
```

4. Run **Cell 05**. It runs the same stream again.

**Cell 05 · Run the stream again**

```python
load_large_orders()
```

**Expected:** 3. Only the 2 new rows were read, and `O4` qualified. No row was added twice.

### Step 3 — Keep a running total

**Work in** · Notebook · **Cells 06–08**

The first stream only added rows. A total by city changes existing rows, so it needs another **output mode**.

| Output mode | What is written each time | Typical use |
|---|---|---|
| `append` | New result rows only | Filtering and loading |
| `complete` | The whole result | Small aggregations |
| `update` | Rows that changed | Aggregations to sinks that can update |

1. Run **Cell 06**. It defines the total by city.

**Cell 06 · Define the running total**

```python
from pyspark.sql import functions as F

def load_city_totals():
    (spark.readStream.table("workspace.tg117_0801.source")
        .groupBy("city")
        .agg(F.sum("amount").alias("total"))
        .writeStream
        .outputMode("complete")
        .option("checkpointLocation", "/Volumes/workspace/tg117_0801/checkpoints/city_totals")
        .trigger(availableNow=True)
        .toTable("workspace.tg117_0801.city_totals")
        .awaitTermination())
    display(spark.table("workspace.tg117_0801.city_totals").orderBy("city"))
```

2. Run **Cell 07**.

**Cell 07 · Run the running total**

```python
load_city_totals()
```

**Expected:** Delhi 800, Mumbai 2500, Pune 10500.

3. Run **Cell 08**. It adds a Delhi order and runs the total again.

**Cell 08 · Add an order and update the total**

```python
spark.sql("INSERT INTO workspace.tg117_0801.source VALUES ('O6','Delhi',200)")
load_city_totals()
```

**Expected:** Delhi becomes 1000. The stream kept the earlier sum and added only the new order.

<details>
<summary><b>Restart the lab</b></summary>

Run this cell, then start again at Step 1. It removes the checkpoints too. A checkpoint without its target table would skip rows that were already read.

**Cell 09 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS workspace.tg117_0801 CASCADE")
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

Without a watermark, Spark would have to keep every window in memory for ever.

</details>

<details>
<summary><b>Triggers on other compute</b></summary>

On classic compute a stream can also run continuously or every fixed interval. Lakeflow pipelines have their own continuous mode.

</details>

## Check your understanding

1. What does the checkpoint store?
2. Why can't the city total use `append` here?
3. What does `availableNow` do?

## FAQ

<details>
<summary><b>If the stream stops after each run, why call it streaming?</b></summary>

It still processes data incrementally and remembers its progress. You schedule it as often as you need fresh data.

</details>

## References

- [Structured Streaming](https://docs.databricks.com/aws/en/structured-streaming/)
- [Serverless streaming](https://docs.databricks.com/aws/en/compute/serverless/streaming)
- [Watermarks](https://docs.databricks.com/aws/en/structured-streaming/watermarks)
