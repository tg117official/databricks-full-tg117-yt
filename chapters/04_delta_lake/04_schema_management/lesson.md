# 04.04 — Schema management

**Free Edition**

## What is schema management?

Your orders table has four columns. One day the incoming data has a fifth, called `coupon`. Should the table accept it?

A **schema** is the list of column names and their types. **Schema management** means deciding which changes to that list are allowed.

| Term | Meaning | Example |
|---|---|---|
| Schema drift | The incoming fields have changed | `coupon` appears one day |
| Schema enforcement | Delta blocks a write that doesn’t fit the table | The first `coupon` write fails |
| Schema evolution | You allow the table’s schema to change | Add `coupon` with `mergeSchema` |

## What happens when a new column arrives?

```mermaid
flowchart TD
    A["Monday · order_id, product, quantity, amount"] --> B["Tuesday · add coupon"]
    B --> C["Plain append · rejected"]
    C --> D["Still 2 rows · 4 columns"]
    D -->|Approve with mergeSchema| E["4 rows · 5 columns"]
```

The table stays safe until you check the new field and decide to accept it.

| If the change is… | What to do |
|---|---|
| A new column you have confirmed | Allow `mergeSchema` for this write |
| A bad value such as `'free'` in an amount | Correct the value. A wider number type still can’t hold this text |
| A planned type change or removed column | Use `overwriteSchema` for a controlled rebuild. Some number conversions are already safe |

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

Create `lab_0404` in Catalog Explorer before running the first cell. Reserve `tg117_0404` inside it for this exercise.

<details>
<summary><b>Create the lab_0404 catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_0404` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_0404`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

## Exercise

### Step 1 — Append whatever arrives

**Work in** · Notebook · **Cells 01–03**

Monday's table has 2 orders and 4 columns. Tuesday's batch has 2 orders and a `coupon` column.

1. Run **Cell 01 · Create Monday's table**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS lab_0404.tg117_0404")
table = "lab_0404.tg117_0404.orders"

monday = spark.createDataFrame(
    [("O1", "Keyboard", 1, 1500), ("O2", "Mouse", 2, 1000)],
    "order_id STRING, product STRING, quantity INT, amount INT")
monday.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(table)
```

2. Run **Cell 02**. Expect Delta to reject the extra `coupon` column.

**Cell 02 · Append the batch with a new column**

```python
tuesday = spark.createDataFrame(
    [("O3", "Monitor", 1, 9000, "DEC10"), ("O4", "Webcam", 1, 2500, None)],
    "order_id STRING, product STRING, quantity INT, amount INT, coupon STRING")
tuesday.write.mode("append").saveAsTable(table)
```

**Expected:** an error about a schema mismatch.

3. Run **Cell 03 · Count after the rejected write**

```sql
SELECT COUNT(*) AS rows FROM lab_0404.tg117_0404.orders;
```

**Expected:** 2. Enforcement kept the table as it was.

### Step 2 — Allow the new column

**Work in** · Notebook · **Cells 04–05**

The team confirms that `coupon` is a real new field, so you allow it for this write. What will `coupon` hold for Monday's two rows?

1. Run **Cell 04**. It appends with `mergeSchema`.

**Cell 04 · Append with schema evolution**

```python
tuesday.write.mode("append").option("mergeSchema", "true").saveAsTable(table)
```

2. Run **Cell 05 · Read the evolved table**

```sql
SELECT * FROM lab_0404.tg117_0404.orders ORDER BY order_id;
```

**Expected:** 4 rows and 5 columns. Compare the new field.

| Order | `coupon` | Reason |
|---|---|---|
| `O1`, `O2` | `NULL` | Monday’s rows predate the column |
| `O3` | **`DEC10`** | Tuesday’s batch supplies a code |
| `O4` | `NULL` | Tuesday’s batch supplies no code |

> [!IMPORTANT]
> Don't put `mergeSchema` on every job by habit. A misspelled column such as `cupon` would become a new column.

### Step 3 — Keep bad values out

**Work in** · Notebook · **Cells 06–07**

Wednesday's batch has the amount `"free"` for one order. The column already exists. The value cannot be converted to a number.

1. Run **Cell 06**. Expect a cast error for `free`.

**Cell 06 · Insert a value of the wrong type**

```sql
INSERT INTO lab_0404.tg117_0404.orders VALUES ('O5', 'Lamp', 1, 'free', NULL);
```

**Expected:** a cast error for the value `free`. No row is saved.

2. Run **Cell 07 · Insert the corrected value**

```sql
INSERT INTO lab_0404.tg117_0404.orders VALUES ('O5', 'Lamp', 1, 700, NULL);
```

**Expected:** 1 row inserted.

### Step 4 — Change a column type on purpose

**Work in** · Notebook · **Cells 08–09**

Finance now needs paise, so `amount` must be `DECIMAL(10,2)` instead of `INT`. This changes a column that already holds data. One safe way for a small table is to rewrite it with the new schema.

1. Run **Cell 08 · Rebuild with a new column type**

```python
from pyspark.sql import functions as F

(spark.table(table)
    .withColumn("amount", F.col("amount").cast("decimal(10,2)"))
    .write.mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(table))
```

2. Run **Cell 09 · Show the new schema**

```sql
DESCRIBE TABLE lab_0404.tg117_0404.orders;
```

**Expected:** `amount` is `decimal(10,2)`, and the other 4 columns are unchanged.

> [!WARNING]
> `overwriteSchema` replaces the whole table. Readers that expect the old type can break, so tell them first.

<details>
<summary><b>Restart the lab</b></summary>

Run **Cell 01** again to get Monday's table. To remove everything, run this cell.

**Cell 10 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS lab_0404.tg117_0404 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>Rename or drop a column</b></summary>

Renaming or dropping a column without rewriting data needs **column mapping**, which lets the table keep its own names apart from the names in the files.

```sql
ALTER TABLE lab_0404.tg117_0404.orders SET TBLPROPERTIES ('delta.columnMapping.mode' = 'name');
ALTER TABLE lab_0404.tg117_0404.orders RENAME COLUMN coupon TO coupon_code;
```

Older readers may not be able to read a table with column mapping.

</details>

<details>
<summary><b>Drift in file ingestion</b></summary>

When files are the source, Auto Loader can detect new columns and keep values that don't fit in a separate column.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. What did enforcement protect in Step 1?
2. When is `mergeSchema` the wrong tool?
3. How does `overwriteSchema` differ from `mergeSchema`?

</details>

<details>
<summary><b>Does a missing column also fail the write?</b></summary>

No. If a batch has fewer columns, Delta saves `NULL` in the missing ones, unless the column is `NOT NULL`.

</details>

## References

- [Schema enforcement](https://docs.databricks.com/aws/en/tables/schema-enforcement)
- [Update a table schema](https://docs.databricks.com/aws/en/tables/update-schema)
- [Column mapping](https://docs.databricks.com/aws/en/tables/features/column-mapping)

---

[Course map](../../../README.md) · **Next** · [04.05 — MERGE and idempotency](../05_merge_and_idempotency/lesson.md)
