# 05.02 — Spark read and write

**Free Edition**

## One bad price changes the whole column

Monday's price file loads `price` as a number. Tuesday's file has one value `unknown`, and the same code now loads all 3 prices as text, so sorting puts 500 after 1500. How do you read files the same way every day and write them without losing or repeating data?

| Day | Values in the file | Type Spark inferred |
|---|---|---|
| Monday | 1500, 500, 9000 | Number |
| Tuesday | 1500, 500, unknown | Text |

## The big picture

A **DataFrame** is a table of rows and named columns that Spark processes. A **reader** turns a source into a DataFrame, and a **writer** saves it. A **schema** fixes the column names and types.

```mermaid
flowchart LR
    F["File"] -->|"spark.read + schema + options"| D["DataFrame"] -->|"write + mode"| T["Delta table"]
```

| Write mode | What happens to existing rows |
|---|---|
| `append` | Kept; new rows are added |
| `overwrite` | Replaced |
| `errorifexists` (default) | The write fails if the table exists |
| `ignore` | Nothing is written if the table exists |

`overwrite` is safe to rerun only when each run holds the complete data set. When a run holds only new or changed rows, use `append` with a check for repeats, or `MERGE`.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the files.

---

## Exercise

### Step 1 — Approach 1: let Spark infer the schema

**Work in** · Notebook · **Cells 01–02**

**Schema inference** means Spark reads the data and guesses each type. Predict what type `price` gets on each day.

1. Run **Cell 01**. It writes Monday's and Tuesday's files.

**Cell 01 · Write two price files**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.tg117_0502")
spark.sql("CREATE VOLUME IF NOT EXISTS workspace.tg117_0502.landing")
root = "/Volumes/workspace/tg117_0502/landing"

dbutils.fs.put(f"{root}/monday.csv", "product_id,price\nP1,1500\nP2,500\nP3,9000\n", True)
dbutils.fs.put(f"{root}/tuesday.csv", "product_id,price\nP1,1500\nP2,500\nP3,unknown\n", True)
```

2. Run **Cell 02**. It infers the schema of both files.

**Cell 02 · Infer both schemas**

```python
for day in ["monday", "tuesday"]:
    df = spark.read.option("header", True).option("inferSchema", True).csv(f"{root}/{day}.csv")
    print(day, df.dtypes)
```

**Expected:** `price` is `int` for Monday and `string` for Tuesday. The type depends on the data.

### Step 2 — Approach 2: declare the schema

**Work in** · Notebook · **Cells 03–05**

You state the type you expect. A reader then has to decide what to do with `unknown`, and you choose that with the `mode` option.

| Read mode | A line that does not fit |
|---|---|
| `PERMISSIVE` (default) | The bad value becomes `NULL` |
| `DROPMALFORMED` | The line is removed |
| `FAILFAST` | The read stops with an error |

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

2. Run **Cell 04**. It reads the same file in `FAILFAST` mode.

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

3. Run **Cell 05**. It reads Monday's file with the same schema.

**Cell 05 · Read Monday's file**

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

Monday's 3 rows go into a table. Then the same job runs again, as after a retry. Predict the row count after each mode.

1. Run **Cell 06**. It appends Monday twice.

**Cell 06 · Append twice**

```python
table = "workspace.tg117_0502.prices"
monday.write.mode("overwrite").saveAsTable(table)
monday.write.mode("append").saveAsTable(table)
print(spark.table(table).count())
```

**Expected:** 6. Each product appears twice.

2. Run **Cell 07**. It overwrites twice.

**Cell 07 · Overwrite twice**

```python
monday.write.mode("overwrite").saveAsTable(table)
monday.write.mode("overwrite").saveAsTable(table)
print(spark.table(table).count())
```

**Expected:** 3.

3. Run **Cell 08**. It writes without choosing a mode.

**Cell 08 · Write with the default mode**

```python
monday.write.saveAsTable(table)
```

**Expected:** an error that the table already exists.

**Check your result.**

| Mode | Rows after two runs | Safe to retry |
|---|---:|---|
| `append` | 6 | No |
| `overwrite` | 3 | Yes, but older data is replaced |

To add only new data safely, use `MERGE` or a tool that tracks loaded files, such as `COPY INTO`.

<details>
<summary><b>Restart the lab</b></summary>

Run this cell, then start again at Step 1.

**Cell 09 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS workspace.tg117_0502 CASCADE")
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

## Check your understanding

1. Why is inference risky in a daily job?
2. Which read mode stops the job on bad input?
3. Which write mode gives the same count when the job is retried?

## FAQ

<details>
<summary><b>Does spark.read load the file at once?</b></summary>

Not the full data. Spark reads it when an action such as `count`, `display`, or a write needs it.

</details>

## References

- [CSV options](https://docs.databricks.com/aws/en/query/formats/csv)
- [Selective overwrite](https://docs.databricks.com/aws/en/delta/selective-overwrite)
