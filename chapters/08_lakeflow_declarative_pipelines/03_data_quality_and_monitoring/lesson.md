# 08.03 — Data quality and monitoring

**Free Edition**

## What is a data quality expectation?

An order arrives with no ID. Another has a negative amount. Should the pipeline keep them, remove them or stop?

An **expectation** is a named rule on a pipeline dataset, such as “the amount must be above 0”. You also choose what happens to a row that breaks it.

| If a bad row should… | Use | What happens |
|---|---|---|
| Stay, but be counted | `expect` | The row is kept and the run continues |
| Be left out | `expect_or_drop` | The row is excluded and counted, and the run continues |
| Stop the load | `expect_or_fail` | The update for that flow fails |

A **flow** is the part of a pipeline that loads one dataset.

## How does the choice change the total?

Four orders add up to **2,600**. The one with no ID is worth 700, and the negative one is −100.

```mermaid
flowchart TD
    A["4 rows · 2,600"] -->|Drop missing ID| B["3 rows · 1,900"]
    B -->|Warn on negative| C["Run 1 · keep O3"]
    B -->|Drop negative too| D["Run 2 · O1 and O2 · 2,000"]
```

The lab first combines `expect` with `expect_or_drop`. The second run drops rows that break either rule, using `expect_all_or_drop`.

The **event log** is the pipeline’s record of what happened, including how many rows passed and failed each rule. It doesn’t keep the rejected rows. To look at those later, save them in a separate **quarantine** table.

## What you need

- A Databricks Free Edition workspace.
- A new notebook for the data and checks.
- No other active ETL pipeline.

Create `lab_0803` in Catalog Explorer before running the first cell. Reserve `tg117_0803` inside it for this exercise.

<details>
<summary><b>Create the lab_0803 catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_0803` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_0803`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

## Exercise

### Step 1 — Create the data and the pipeline

**Work in** · Notebook for **Cell 01**, then the pipeline editor for **Cell 02**

Here are the 4 orders. A missing ID will drop the row, while a negative amount will only warn. How many rows will reach `silver_orders`?

| order_id | amount | Problem |
|---|---:|---|
| `O1` | 1500 | None |
| `O2` | 500 | None |
| `O3` | -100 | Negative amount |
| (empty) | 700 | No order ID |

1. Run **Cell 01 · Create the source orders**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS lab_0803.tg117_0803")
spark.createDataFrame(
    [("O1", 1500), ("O2", 500), ("O3", -100), (None, 700)],
    "order_id STRING, amount INT"
).write.mode("overwrite").saveAsTable("lab_0803.tg117_0803.source_orders")
```

2. In the left sidebar, click **New**, then **ETL pipeline**.
3. Name it `tg117_0803_pipeline`.
4. Set the default catalog to `lab_0803` and the default schema to `tg117_0803`.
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

8. In the notebook, run **Cell 03 · Read the filtered rows**

```python
display(spark.table("lab_0803.tg117_0803.silver_orders").orderBy("order_id"))
```

**Expected:** `O1`, `O2` and `O3` remain. Their amounts add up to **1,500 + 500 − 100 = 1,900**. A warning keeps the row.

### Step 2 — Drop the bad amount too

**Work in** · Pipeline editor for **Cell 04**, then notebook

A warning isn't enough here, because a negative amount makes the report wrong.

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
3. In the notebook, run **Cell 05 · Count and total the filtered rows**

```python
display(spark.sql("SELECT COUNT(*) AS rows, SUM(amount) AS revenue FROM lab_0803.tg117_0803.silver_orders"))
```

**Expected:** 2 rows and revenue 2000.

### Step 3 — Read the event log

**Work in** · Notebook · **Cell 06**

The event log keeps these counts for each run, so you can track quality over time.

1. Run **Cell 06 · Query the expectation counts**

```sql
SELECT timestamp, e.name, e.passed_records, e.failed_records
FROM (
  SELECT timestamp,
         explode(from_json(details:flow_progress.data_quality.expectations,
           'array<struct<name STRING, dataset STRING, passed_records INT, failed_records INT>>')) AS e
  FROM event_log(TABLE(lab_0803.tg117_0803.silver_orders))
  WHERE event_type = 'flow_progress'
)
ORDER BY timestamp DESC, e.name;
```

**Expected:** rows for both rules with their passed and failed counts, newest run first.

> [!NOTE]
> A dropped row is gone from the target, and the log keeps only its count. If someone must investigate the rows, also write them to a quarantine table with the opposite condition.

<details>
<summary><b>Restart the lab</b></summary>

1. In **Jobs & Pipelines**, delete `tg117_0803_pipeline`.
2. Run this cell.

**Cell 07 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS lab_0803.tg117_0803 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>AUTO CDC</b></summary>

`create_auto_cdc_flow` applies change events to a streaming table, handling order, deletes, and SCD Type 1 or 2 for you. It replaces a hand-written `MERGE`.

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

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. Which expectation keeps a bad row and only counts it?
2. When would you use `expect_or_fail`?
3. Where can you read the counts from earlier runs?

</details>

<details>
<summary><b>Is an expectation the same as a table constraint?</b></summary>

No. A `CHECK` constraint rejects a write. An expectation can warn, drop or fail. Warn and drop record quality counts.

</details>

## References

- [Expectations](https://docs.databricks.com/aws/en/ldp/expectations)
- [Python expectations reference](https://docs.databricks.com/aws/en/ldp/developer/ldp-python-ref-expectations)
- [AUTO CDC](https://docs.databricks.com/aws/en/ldp/cdc)

---

[Course map](../../../README.md) · **Next** · [09.01 — Jobs and task dependencies](../../09_lakeflow_jobs/01_jobs_and_task_dependencies/lesson.md)
