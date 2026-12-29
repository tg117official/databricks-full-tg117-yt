# 04.04 — Schema management

**Free Edition**

## A new column arrives on Tuesday

The order feed starts sending a fifth column, `coupon`. The table has 4 columns, so Tuesday's load of 2 rows fails. How do you accept a change you want and still block a change you don't want?

| Day | Columns in the batch | Result of a plain append |
|---|---:|---|
| Monday | 4 | 2 rows saved |
| Tuesday | 5 | Error, 0 rows saved |

## The big picture

A **schema** here means the column names and types of a table. **Schema enforcement** rejects a write that does not fit. **Schema evolution** changes the table's schema because you asked for it. **Schema drift** is the source changing its columns over time.

```mermaid
flowchart LR
    B["New batch"] --> F{"Fits the table schema?"}
    F -->|yes| S["Saved"]
    F -->|no| A{"Did you allow the change?"}
    A -->|no| E["Error"]
    A -->|yes| C["Schema changes, then saved"]
```

| Change in the batch | What to use |
|---|---|
| New column you want | `mergeSchema` |
| Wrong type in a value | Fix the value; keep enforcement |
| A column must change type or go away for good | `overwriteSchema`, as a planned rebuild |

Two schemas can differ: the one you read the batch with, and the one the target table has. Some type changes are safe, such as a small whole number into a larger one. A value such as `'free'` can't become a number.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

---

## Exercise

### Step 1 — Approach 1: append whatever arrives

**Work in** · Notebook · **Cells 01–03**

Monday's table has 2 orders and 4 columns. Tuesday's batch has 2 orders and a `coupon` column.

1. Run **Cell 01**. It creates Monday's table.

**Cell 01 · Create Monday's table**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.tg117_0404")
table = "workspace.tg117_0404.orders"

monday = spark.createDataFrame(
    [("O1", "Keyboard", 1, 1500), ("O2", "Mouse", 2, 1000)],
    "order_id STRING, product STRING, quantity INT, amount INT")
monday.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(table)
```

2. Run **Cell 02**. It appends Tuesday's batch.

**Cell 02 · Append the batch with a new column**

```python
tuesday = spark.createDataFrame(
    [("O3", "Monitor", 1, 9000, "DEC10"), ("O4", "Webcam", 1, 2500, None)],
    "order_id STRING, product STRING, quantity INT, amount INT, coupon STRING")
tuesday.write.mode("append").saveAsTable(table)
```

**Expected:** an error about a schema mismatch.

3. Run **Cell 03**. It counts the table.

**Cell 03 · Count after the rejected write**

```sql
SELECT COUNT(*) AS rows FROM workspace.tg117_0404.orders;
```

**Expected:** 2. Enforcement kept the table as it was.

### Step 2 — Approach 2: allow the new column

**Work in** · Notebook · **Cells 04–05**

The team confirms that `coupon` is a real new field. You allow it for this write. Predict: what will `coupon` hold for Monday's two rows?

1. Run **Cell 04**. It appends with `mergeSchema`.

**Cell 04 · Append with schema evolution**

```python
tuesday.write.mode("append").option("mergeSchema", "true").saveAsTable(table)
```

2. Run **Cell 05**. It reads the table.

**Cell 05 · Read the evolved table**

```sql
SELECT * FROM workspace.tg117_0404.orders ORDER BY order_id;
```

**Expected:** 4 rows and 5 columns. `coupon` is `NULL` for `O1` and `O2`, because they were saved before the column existed.

> [!IMPORTANT]
> Don't put `mergeSchema` on every job by habit. A misspelled column such as `cupon` would become a new column.

### Step 3 — Keep bad values out

**Work in** · Notebook · **Cells 06–07**

Wednesday's batch has the amount `"free"` for one order. That is not a new column; it is a wrong value.

1. Run **Cell 06**. It inserts the bad value.

**Cell 06 · Insert a value of the wrong type**

```sql
INSERT INTO workspace.tg117_0404.orders VALUES ('O5', 'Lamp', 1, 'free', NULL);
```

**Expected:** a cast error for the value `free`. No row is saved.

2. Run **Cell 07**. It inserts the corrected row.

**Cell 07 · Insert the corrected value**

```sql
INSERT INTO workspace.tg117_0404.orders VALUES ('O5', 'Lamp', 1, 700, NULL);
```

**Expected:** 1 row inserted.

### Step 4 — Change a column type on purpose

**Work in** · Notebook · **Cells 08–09**

Finance now needs paise, so `amount` must be `DECIMAL(10,2)` instead of `INT`. This changes a column that already holds data. One safe way for a small table is to rewrite it with the new schema.

1. Run **Cell 08**. It rewrites the table with the new type.

**Cell 08 · Rebuild with a new column type**

```python
from pyspark.sql import functions as F

(spark.table(table)
    .withColumn("amount", F.col("amount").cast("decimal(10,2)"))
    .write.mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(table))
```

2. Run **Cell 09**. It shows the schema.

**Cell 09 · Show the new schema**

```sql
DESCRIBE TABLE workspace.tg117_0404.orders;
```

**Expected:** `amount` is `decimal(10,2)`, and the other 4 columns are unchanged.

> [!WARNING]
> `overwriteSchema` replaces the whole table. Readers that expect the old type can break, so tell them first.

<details>
<summary><b>Restart the lab</b></summary>

Run **Cell 01** again to get Monday's table. To remove everything, run this cell.

**Cell 10 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS workspace.tg117_0404 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>Rename or drop a column</b></summary>

Renaming or dropping a column without rewriting data needs **column mapping**, which lets the table keep its own names apart from the names in the files.

```sql
ALTER TABLE workspace.tg117_0404.orders SET TBLPROPERTIES ('delta.columnMapping.mode' = 'name');
ALTER TABLE workspace.tg117_0404.orders RENAME COLUMN coupon TO coupon_code;
```

Older readers may not be able to read a table with column mapping.

</details>

<details>
<summary><b>Drift in file ingestion</b></summary>

When files are the source, Auto Loader can detect new columns and keep values that don't fit in a separate column. Chapter 08 shows both.

</details>

## Check your understanding

1. What did enforcement protect in Step 1?
2. When is `mergeSchema` the wrong tool?
3. How does `overwriteSchema` differ from `mergeSchema`?

## FAQ

<details>
<summary><b>Does a missing column also fail the write?</b></summary>

No. If a batch has fewer columns, Delta saves `NULL` in the missing ones, unless the column is `NOT NULL`.

</details>

## References

- [Schema enforcement](https://docs.databricks.com/aws/en/tables/schema-enforcement)
- [Update a table schema](https://docs.databricks.com/aws/en/tables/update-schema)
- [Column mapping](https://docs.databricks.com/aws/en/tables/features/column-mapping)
