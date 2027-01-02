# 05.02 — Spark read and write

**Free Edition**

## How does Spark read and write data?

Spark reads a file into a **DataFrame**, which holds rows with named columns. You then write that DataFrame somewhere, such as a Delta table.

You make one choice at each end. When reading, you decide what type each column should be. When writing, you decide what happens to rows that are already there.

## Why declare the column types?

A **schema** lists the column names and types. **Schema inference** lets Spark guess the types from the file. An explicit schema tells Spark what you expect before it reads.

Guessing can change from day to day. One `unknown` in a price column turns the whole column into text, and as text `1500` sorts before `500`.

| File | Input prices | Inferred `price` | Declared `price INT` in permissive mode |
|---|---|---|---|
| Monday | 1500, 500, 9000 | `int` | 1500, 500, 9000 |
| Tuesday | 1500, 500, unknown | `string` | 1500, 500, **`NULL`** |

With a declared schema, you also choose what to do with a line that doesn’t fit.

```mermaid
flowchart TD
    P["P3,unknown"] --> F{"Read mode"}
    F -->|PERMISSIVE| N["Keep P3 · price NULL"]
    F -->|FAILFAST| E["Stop the read"]
    F -->|DROPMALFORMED| X["Skip the line"]
```

## What happens to the rows already saved?

| Write mode | On a table that already exists | When you might use it |
|---|---|---|
| `append` | Adds the incoming rows | Every row is new |
| `overwrite` | Replaces the previous rows | You have the complete replacement |
| `errorifexists` (default) | Stops with an error | The table should not exist yet |
| `ignore` | Leaves the table alone | Create it only once |

If some rows may already be there, check for repeats before you append, or use `MERGE`.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the files.

Create `lab_0502` in Catalog Explorer before running the first cell. Reserve `tg117_0502` inside it for this exercise.

<details>
<summary><b>Create the lab_0502 catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_0502` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_0502`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

## Exercise

### Step 1 — Let Spark infer the schema

**Work in** · Notebook · **Cells 01–02**

Compare the type of `price` in the two files.

1. Run **Cell 01 · Write two price files**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS lab_0502.tg117_0502")
spark.sql("CREATE VOLUME IF NOT EXISTS lab_0502.tg117_0502.landing")
root = "/Volumes/lab_0502/tg117_0502/landing"

dbutils.fs.put(f"{root}/monday.csv", "product_id,price\nP1,1500\nP2,500\nP3,9000\n", True)
dbutils.fs.put(f"{root}/tuesday.csv", "product_id,price\nP1,1500\nP2,500\nP3,unknown\n", True)
```

2. Run **Cell 02 · Infer both schemas**

```python
for day in ["monday", "tuesday"]:
    df = spark.read.option("header", True).option("inferSchema", True).csv(f"{root}/{day}.csv")
    print(day, df.dtypes)
```

**Expected:** `price` is `int` for Monday and `string` for Tuesday. The type depends on the data.

### Step 2 — Declare the schema

**Work in** · Notebook · **Cells 03–05**

Now you tell Spark that `price` is a number. It still has to handle `unknown`, and the `mode` option says how.

1. Run **Cell 03**. It reads Tuesday's file in the default mode and keeps the bad line's text.

**Cell 03 · Read with a schema and keep bad text**

```python
schema = "product_id STRING, price INT, _bad_line STRING"

tuesday = (spark.read
    .option("header", True)
    .option("columnNameOfCorruptRecord", "_bad_line")
    .schema(schema)
    .csv(f"{root}/tuesday.csv"))
display(tuesday)
```

**Expected:** 3 rows. `P3` has `price` `NULL` and `_bad_line` `P3,unknown`. The other rows have no bad line.

2. Run **Cell 04**. Expect `FAILFAST` to stop at `P3,unknown`.

**Cell 04 · Fail on the first bad line**

```python
(spark.read
    .option("header", True)
    .option("mode", "FAILFAST")
    .schema("product_id STRING, price INT")
    .csv(f"{root}/tuesday.csv")
    .collect())
```

**Expected:** an error that reading `tuesday.csv` failed. The job stops instead of loading a `NULL`.

3. Run **Cell 05 · Read Monday's file**

```python
monday = (spark.read
    .option("header", True)
    .schema("product_id STRING, price INT")
    .csv(f"{root}/monday.csv"))
display(monday.orderBy("price"))
```

**Expected:** 500, 1500, 9000, sorted as numbers.

### Step 3 — Write with the right mode

**Work in** · Notebook · **Cells 06–08**

Monday's 3 rows go into a table. Then the same job runs again, as it might after a retry. What row count will each mode give?

1. Run **Cell 06 · Write Monday’s rows, then append the same rows once**

```python
table = "lab_0502.tg117_0502.prices"
monday.write.mode("overwrite").saveAsTable(table)
monday.write.mode("append").saveAsTable(table)
print(spark.table(table).count())
```

**Expected:** 6. Each product appears twice.

2. Run **Cell 07 · Overwrite twice**

```python
monday.write.mode("overwrite").saveAsTable(table)
monday.write.mode("overwrite").saveAsTable(table)
print(spark.table(table).count())
```

**Expected:** 3.

3. Run **Cell 08**. Expect the default mode to reject the existing table.

**Cell 08 · Write with the default mode**

```python
monday.write.saveAsTable(table)
```

**Expected:** an error that the table already exists.

**Check your result.**

| Retry mode | After first write | Same file again | Why |
|---|---:|---:|---|
| `append` | 3 | **6** | Each product appears twice |
| `overwrite` | 3 | **3** | The file replaces the old rows |

To add only new data safely, use `MERGE` or a tool that tracks loaded files, such as `COPY INTO`.

<details>
<summary><b>Restart the lab</b></summary>

Run this cell, then start again at Step 1.

**Cell 09 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS lab_0502.tg117_0502 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>Replace only part of a table</b></summary>

`replaceWhere` overwrites the rows that match a condition and keeps the rest, which makes reloading one day safe to repeat.

```text
df.write.mode("overwrite").option("replaceWhere", "order_date = '2026-12-01'").saveAsTable(table)
```

</details>

<details>
<summary><b>The older Delta history of an overwrite</b></summary>

An overwrite of a Delta table creates a new version. You can still read the previous version with time travel while its files are retained.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. Why is inference risky in a daily job?
2. Which read mode stops the job on bad input?
3. Which write mode gives the same count when the job is retried?

</details>

<details>
<summary><b>Does spark.read load the file at once?</b></summary>

Not the full data. Spark reads it when an action such as `count`, `display`, or a write needs it.

</details>

## References

- [CSV options](https://docs.databricks.com/aws/en/query/formats/csv)
- [Selective overwrite](https://docs.databricks.com/aws/en/delta/selective-overwrite)

---

[Course map](../../../README.md) · **Next** · [05.03 — Data transformation](../03_data_transformation/lesson.md)
