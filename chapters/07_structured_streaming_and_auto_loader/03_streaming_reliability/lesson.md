# 07.03 — Streaming reliability

**Free Edition**

## How do you restart after a file changes shape?

The first file loads two rows. File 2 adds `coupon`. File 3 sends `"amount":"free"`. Auto Loader needs to handle two different problems, a new column and a value of the wrong type.

Auto Loader stores the column names and types in the **schema location**. The **checkpoint** records progress. The **Delta table** holds the orders.

```mermaid
flowchart TD
    A["File 1 · 2 rows"] --> B["Restart · still 2"]
    B --> C["File 2 · coupon detected"]
    C --> D["Expected stop · schema saved"]
    D --> E["Restart · 3 rows"]
    E --> F["File 3 · 4 rows, free rescued"]
```

| Input change | What to look for |
|---|---|
| New column | **Schema evolution** adds `coupon` to the tracked schema. Restart from the same checkpoint to load `O3`. |
| Unexpected value | `O4` gets a `NULL` amount. `_rescued_data` keeps `free` and its source path for investigation. |

A checkpoint tracks files. If two different files contain the same order, both copies can reach the table.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the folders and the first file.

Create `lab_0703` in Catalog Explorer before running the first cell. Reserve `tg117_0703` inside it for this exercise.

<details>
<summary><b>Create the lab_0703 catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_0703` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_0703`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

## Exercise

### Step 1 — Load the first file

**Work in** · Notebook · **Cells 01–03**

The first file has 2 orders with 2 fields.

1. Run **Cell 01 · Create file 1**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS lab_0703.tg117_0703")
spark.sql("CREATE VOLUME IF NOT EXISTS lab_0703.tg117_0703.files")
root = "/Volumes/lab_0703/tg117_0703/files"

dbutils.fs.put(f"{root}/landing/orders_01.json",
    '{"order_id":"O1","amount":1500}\n{"order_id":"O2","amount":500}\n', True)
```

2. Run **Cell 02 · Define the load**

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
        .toTable("lab_0703.tg117_0703.orders")
        .awaitTermination())
    print(spark.table("lab_0703.tg117_0703.orders").count())
```

`mergeSchema` on the writer lets the Delta table gain the new column too.

3. Run **Cell 03 · Run the load**

```python
load_orders()
```

**Expected:** 2.

### Step 2 — Restart with the same checkpoint

**Work in** · Notebook · **Cell 04**

A job that failed or was stopped is simply started again. Predict the count.

1. Run **Cell 04 · Restart the load**

```python
load_orders()
```

**Expected:** 2. The checkpoint already lists `orders_01.json`.

> [!CAUTION]
> Don't delete or share a checkpoint. Deleting it makes the stream read everything again. Each stream needs its own.

### Step 3 — A new column arrives

**Work in** · Notebook · **Cells 05–07**

File 2 adds `coupon` to one order. **Cell 06 should stop with an unknown field error.** Continue with the restart cell using the same checkpoint.

1. Run **Cell 05 · Add a file with a new field**

```python
dbutils.fs.put(f"{root}/landing/orders_02.json",
    '{"order_id":"O3","amount":9000,"coupon":"DEC10"}\n', True)
```

2. Run **Cell 06 · Run and see the stream stop**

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

1. Run **Cell 08 · Add a file with a wrong type**

```python
dbutils.fs.put(f"{root}/landing/orders_03.json", '{"order_id":"O4","amount":"free"}\n', True)
```

2. Run **Cell 09 · Load the wrong value**

```python
load_orders()
```

**Expected:** 4. The stream does not stop.

3. Run **Cell 10 · Look for the rescued value**

```python
display(spark.table("lab_0703.tg117_0703.orders").orderBy("order_id"))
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
spark.sql("DROP SCHEMA IF EXISTS lab_0703.tg117_0703 CASCADE")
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

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. Why did the stream stop in Cell 06?
2. Where did the value `free` go?
3. What would happen if you deleted the checkpoint and ran the load again?

</details>

<details>
<summary><b>Can I fix the schema location by hand?</b></summary>

Don't edit files in it. Use schema hints, `cloudFiles.schemaHints`, to set the type you want for a column.

</details>

## References

- [Schema inference and evolution](https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/schema)
- [Streaming checkpoints](https://docs.databricks.com/aws/en/structured-streaming/checkpoints)

---

[Course map](../../../README.md) · **Next** · [08.01 — Declarative pipeline fundamentals](../../08_lakeflow_declarative_pipelines/01_declarative_pipeline_fundamentals/lesson.md)
