# 09.03 — Data quality and monitoring

**Free Edition**

## The total includes a negative order

A pipeline loads 4 orders. One has a negative amount and one has no order ID, so the revenue report is wrong by the value of both. How do you state the quality rules in the pipeline and see how many rows broke each one?

| Orders | Count | Revenue |
|---|---:|---:|
| All loaded | 4 | 2,600 |
| Valid only | 2 | 2,000 |

## The big picture

An **expectation** is a named rule on a pipeline dataset. You choose what happens to a row that breaks it.

| Decorator | Bad row | Pipeline run |
|---|---|---|
| `expect` | Kept, counted | Continues |
| `expect_or_drop` | Removed, counted | Continues |
| `expect_or_fail` | Not written | Stops |

```mermaid
flowchart LR
    R["Rows"] --> E{"Expectation"}
    E -->|passes| T["Table"]
    E -->|fails: warn| T
    E -->|fails: drop| D["Removed, counted"]
    E -->|fails: fail| X["Run stops"]
```

The **event log** is the pipeline's record of its runs, including these counts.

Dropping a row is not quarantine. The pipeline counts dropped rows but doesn't save them. This lab shows warn and drop; fail is described, not run.

## What you need

- A Databricks Free Edition workspace.
- A new notebook for the data and checks.
- No other active ETL pipeline.

---

## Exercise

### Step 1 — Create the data and the pipeline

**Work in** · Notebook for **Cell 01**, then the pipeline editor for **Cell 02**

The 4 orders are below. Predict how many reach `silver_orders` when a missing ID drops the row and a negative amount only warns.

| order_id | amount | Problem |
|---|---:|---|
| `O1` | 1500 | None |
| `O2` | 500 | None |
| `O3` | -100 | Negative amount |
| (empty) | 700 | No order ID |

1. Run **Cell 01**. It creates the source table.

**Cell 01 · Create the source orders**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.tg117_0903")
spark.createDataFrame(
    [("O1", 1500), ("O2", 500), ("O3", -100), (None, 700)],
    "order_id STRING, amount INT"
).write.mode("overwrite").saveAsTable("workspace.tg117_0903.source_orders")
```

2. In the left sidebar, click **New**, then **ETL pipeline**.
3. Name it `tg117_0903_pipeline`.
4. Set the default catalog to `workspace` and the default schema to `tg117_0903`.
5. Paste **Cell 02** into the Python source file.

**Cell 02 · Define expectations**

```python
from pyspark import pipelines as dp

@dp.materialized_view
@dp.expect_or_drop("has_order_id", "order_id IS NOT NULL")
@dp.expect("positive_amount", "amount > 0")
def silver_orders():
    return spark.read.table("source_orders")
```

6. Click **Run pipeline**.

**Expected:** the run succeeds.

7. Click `silver_orders` in the graph and open its data quality view.

**Expected:** `has_order_id` shows 1 failing row and `positive_amount` shows 1.

8. Run **Cell 03** in the notebook.

**Cell 03 · Read Silver**

```python
display(spark.table("workspace.tg117_0903.silver_orders").orderBy("order_id"))
```

**Expected:** 3 rows: `O1`, `O2`, and `O3`. The warned row is still there.

### Step 2 — Drop the bad amount too

**Work in** · Pipeline editor for **Cell 04**, then notebook

A negative amount makes the report wrong, so warning is not enough.

1. In the source file, replace the definition with **Cell 04**.

**Cell 04 · Drop both kinds of bad row**

```python
from pyspark import pipelines as dp

rules = {"has_order_id": "order_id IS NOT NULL", "positive_amount": "amount > 0"}

@dp.materialized_view
@dp.expect_all_or_drop(rules)
def silver_orders():
    return spark.read.table("source_orders")
```

2. Click **Run pipeline**.
3. Run **Cell 05** in the notebook.

**Cell 05 · Count and total Silver**

```python
display(spark.sql("SELECT COUNT(*) AS rows, SUM(amount) AS revenue FROM workspace.tg117_0903.silver_orders"))
```

**Expected:** 2 rows and revenue 2000.

### Step 3 — Read the event log

**Work in** · Notebook · **Cell 06**

The event log keeps the counts of every run, so you can track quality over time and raise alerts.

1. Run **Cell 06**. It reads the expectation results from the log.

**Cell 06 · Query the expectation counts**

```sql
SELECT timestamp, e.name, e.passed_records, e.failed_records
FROM (
  SELECT timestamp,
         explode(from_json(details:flow_progress.data_quality.expectations,
           'array<struct<name STRING, dataset STRING, passed_records INT, failed_records INT>>')) AS e
  FROM event_log(TABLE(workspace.tg117_0903.silver_orders))
  WHERE event_type = 'flow_progress'
)
ORDER BY timestamp DESC, e.name;
```

**Expected:** rows for both rules with their passed and failed counts, newest run first.

> [!NOTE]
> A dropped row is gone from the target, and the log keeps only its count. If someone must investigate the rows, also write them to a quarantine table with the opposite condition.

<details>
<summary><b>Restart the lab</b></summary>

1. In **Jobs & Pipelines**, delete `tg117_0903_pipeline`.
2. Run this cell.

**Cell 07 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS workspace.tg117_0903 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>AUTO CDC</b></summary>

`create_auto_cdc_flow` applies change events to a streaming table, handling order, deletes, and SCD Type 1 or 2 for you. It replaces the hand-written `MERGE` of Chapter 07.

```text
from pyspark import pipelines as dp

dp.create_streaming_table("customers")
dp.create_auto_cdc_flow(
    target="customers",
    source="customer_events",
    keys=["customer_id"],
    sequence_by="seq",
    apply_as_deletes="op = 'D'",
    stored_as_scd_type="1")
```

</details>

<details>
<summary><b>What to monitor</b></summary>

- Run status and duration.
- Rows written to each dataset.
- Failed expectation counts, compared with earlier runs.
- Notifications on failure, set in the pipeline settings.

</details>

## Check your understanding

1. Which expectation keeps a bad row and only counts it?
2. When would you use `expect_or_fail`?
3. Where can you read the counts from earlier runs?

## FAQ

<details>
<summary><b>Is an expectation the same as a table constraint?</b></summary>

No. A `CHECK` constraint rejects a write. An expectation can warn, drop, or fail, and records the counts.

</details>

## References

- [Expectations](https://docs.databricks.com/aws/en/ldp/expectations)
- [Python expectations reference](https://docs.databricks.com/aws/en/ldp/developer/ldp-python-ref-expectations)
- [AUTO CDC](https://docs.databricks.com/aws/en/ldp/cdc)
