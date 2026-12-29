# 08.03 — Streaming reliability

**Free Edition**

## The source added a column at night

The order app adds a `coupon` field, and one record has `"amount":"free"`. The nightly stream stops, and a restart without its progress would load the old 2 orders again. How do you restart safely, accept the new field, and keep the bad value?

| What happens to the load | Risk |
|---|---|
| Restart with no saved progress | 2 old orders loaded twice |
| New field ignored | Data lost |
| Bad value forced into a number | Value lost or load fails |

## The big picture

A **checkpoint** records what a stream has processed. A restart with the same checkpoint continues from there. **Schema evolution** adds new columns. The **rescued data column** `_rescued_data` keeps values that don't fit the schema.

```mermaid
flowchart LR
    N["New field arrives"] --> F["Stream stops; schema is updated"] --> R["Restart with the same checkpoint"] --> C["Continues, no reload"]
```

| Case | What Auto Loader does by default |
|---|---|
| New column | Records it, then stops the stream once; the next run loads it |
| Value of the wrong type | Puts it in `_rescued_data` |

The checkpoint doesn't remove duplicate records. If the source sends the same order in two files, both are loaded. The rescued column keeps a bad value, but someone still has to fix it.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the folders and the first file.

---

## Exercise

### Step 1 — Load the first file

**Work in** · Notebook · **Cells 01–03**

The first file has 2 orders with 2 fields.

1. Run **Cell 01**. It creates the volume and file 1.

**Cell 01 · Create file 1**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.tg117_0803")
spark.sql("CREATE VOLUME IF NOT EXISTS workspace.tg117_0803.files")
root = "/Volumes/workspace/tg117_0803/files"

dbutils.fs.put(f"{root}/landing/orders_01.json",
    '{"order_id":"O1","amount":1500}\n{"order_id":"O2","amount":500}\n', True)
```

2. Run **Cell 02**. It defines the load.

**Cell 02 · Define the load**

```python
def load_orders():
    (spark.readStream
        .format("cloudFiles")
        .option("cloudFiles.format", "json")
        .option("cloudFiles.inferColumnTypes", "true")
        .option("cloudFiles.schemaLocation", f"{root}/schema")
        .load(f"{root}/landing")
        .writeStream
        .option("checkpointLocation", f"{root}/checkpoint")
        .option("mergeSchema", "true")
        .trigger(availableNow=True)
        .toTable("workspace.tg117_0803.orders")
        .awaitTermination())
    print(spark.table("workspace.tg117_0803.orders").count())
```

`mergeSchema` on the writer lets the Delta table gain the new column too.

3. Run **Cell 03**.

**Cell 03 · Run the load**

```python
load_orders()
```

**Expected:** 2.

### Step 2 — Restart with the same checkpoint

**Work in** · Notebook · **Cell 04**

A job that failed or was stopped is simply started again. Predict the count.

1. Run **Cell 04**.

**Cell 04 · Restart the load**

```python
load_orders()
```

**Expected:** 2. The checkpoint already lists `orders_01.json`.

> [!CAUTION]
> Don't delete or share a checkpoint. Deleting it makes the stream read everything again. Each stream needs its own.

### Step 3 — A new column arrives

**Work in** · Notebook · **Cells 05–07**

File 2 adds `coupon` to one order.

1. Run **Cell 05**. It writes file 2.

**Cell 05 · Add a file with a new field**

```python
dbutils.fs.put(f"{root}/landing/orders_02.json",
    '{"order_id":"O3","amount":9000,"coupon":"DEC10"}\n', True)
```

2. Run **Cell 06**.

**Cell 06 · Run and see the stream stop**

```python
load_orders()
```

**Expected:** an error about an unknown field, naming `coupon`. Auto Loader saved the new schema before it stopped.

3. Run **Cell 07**. This is the restart.

**Cell 07 · Restart after the schema change**

```python
load_orders()
```

**Expected:** 3. In a scheduled job, a retry does this restart for you.

### Step 4 — A wrong value arrives

**Work in** · Notebook · **Cells 08–10**

File 3 has the text `free` where a number belongs.

1. Run **Cell 08**. It writes file 3.

**Cell 08 · Add a file with a wrong type**

```python
dbutils.fs.put(f"{root}/landing/orders_03.json", '{"order_id":"O4","amount":"free"}\n', True)
```

2. Run **Cell 09**.

**Cell 09 · Load the wrong value**

```python
load_orders()
```

**Expected:** 4. The stream does not stop.

3. Run **Cell 10**. It shows the table.

**Cell 10 · Look for the rescued value**

```python
display(spark.table("workspace.tg117_0803.orders").orderBy("order_id"))
```

**Expected:**

| Order | `amount` | `coupon` | `_rescued_data` |
|---|---|---|---|
| `O1` | 1500 | `NULL` | `NULL` |
| `O2` | 500 | `NULL` | `NULL` |
| `O3` | 9000 | `DEC10` | `NULL` |
| `O4` | `NULL` | `NULL` | Contains `free` and the file path |

> [!IMPORTANT]
> A rescued value is not an error message. Check `_rescued_data` in the next layer, or quarantine those rows, so that a `NULL` amount does not slip into a report.

<details>
<summary><b>Restart the lab</b></summary>

Run this cell, then start again at Step 1.

**Cell 11 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS workspace.tg117_0803 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>Other schema evolution modes</b></summary>

| `cloudFiles.schemaEvolutionMode` | New column |
|---|---|
| `addNewColumns` (default without a given schema) | Add it, stop once |
| `rescue` | Keep it in `_rescued_data`, don't stop |
| `failOnNewColumns` | Stop until a person changes the schema |
| `none` | Ignore it |

</details>

<details>
<summary><b>Exactly once</b></summary>

The checkpoint records which input was processed, and the Delta sink records which batch it has committed. Together, a restarted stream writes each batch to the table once. Code that calls an outside system from `foreachBatch` must handle repeats itself.

</details>

## Check your understanding

1. Why did the stream stop in Cell 06?
2. Where did the value `free` go?
3. What would happen if you deleted the checkpoint and ran the load again?

## FAQ

<details>
<summary><b>Can I fix the schema location by hand?</b></summary>

Don't edit files in it. Use schema hints, `cloudFiles.schemaHints`, to set the type you want for a column.

</details>

## References

- [Schema inference and evolution](https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/schema)
- [Streaming checkpoints](https://docs.databricks.com/aws/en/structured-streaming/checkpoints)
