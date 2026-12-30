# 07.02 — Change Data Capture

**Free Edition**

## How do you remove a customer who disappeared from the source?

The source deletes `C2`. A timestamp filter on the current customers has no row left to find. **Change Data Capture (CDC)** sends an event for each insert (`I`), update (`U`) and delete (`D`).

This lab simulates full-row events. The sequence number `seq` tells you which event happened last. The event log keeps the changes. The Delta target keeps only the current customers.

```mermaid
flowchart TD
    A["5 events · 4 keys"] --> B["Latest event for each key"]
    B --> U["Blind upsert · 5 customers"]
    B --> D["MERGE by operation · 3 customers"]
    U --> X["C2 stays and C9 appears"]
    D --> Y["C1, C3 and C4 remain"]
```

## Why sequence matters

`C4` arrives in Chennai at sequence 3 and moves to Kochi at sequence 4. Keeping the last event gives **Kochi**, even if the source rows arrive out of order within this batch.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

## Exercise

### Step 1 — Create the target and the events

**Work in** · Notebook · **Cell 01**

The target has 3 customers. The batch has 5 events, and customer `C4` has two of them.

| `seq` | `op` | Customer | City |
|---:|---|---|---|
| 1 | `U` | `C1` | Mumbai |
| 2 | `D` | `C2` | |
| 3 | `I` | `C4` | Chennai |
| 4 | `U` | `C4` | Kochi |
| 5 | `D` | `C9` | |

1. Run **Cell 01 · Create customers and CDC events**

```sql
CREATE SCHEMA IF NOT EXISTS workspace.tg117_0702;

CREATE OR REPLACE TABLE workspace.tg117_0702.customers AS
SELECT * FROM VALUES ('C1', 'Pune'), ('C2', 'Delhi'), ('C3', 'Pune') AS t(customer_id, city);

CREATE OR REPLACE TABLE workspace.tg117_0702.events AS
SELECT * FROM VALUES
  (1, 'U', 'C1', 'Mumbai'),
  (2, 'D', 'C2', CAST(NULL AS STRING)),
  (3, 'I', 'C4', 'Chennai'),
  (4, 'U', 'C4', 'Kochi'),
  (5, 'D', 'C9', CAST(NULL AS STRING))
AS t(seq, op, customer_id, city);
```

### Step 2 — Approach 1 · Treat every event as an upsert

**Work in** · Notebook · **Cell 02**

This ignores `op`. It works on a copy, so the real table stays unchanged.

1. Run **Cell 02 · Upsert without reading the operation**

```sql
CREATE OR REPLACE TABLE workspace.tg117_0702.customers_upsert_only AS
SELECT * FROM workspace.tg117_0702.customers;

MERGE INTO workspace.tg117_0702.customers_upsert_only t
USING (
  SELECT * FROM workspace.tg117_0702.events
  QUALIFY ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY seq DESC) = 1
) s
ON t.customer_id = s.customer_id
WHEN MATCHED THEN UPDATE SET t.city = s.city
WHEN NOT MATCHED THEN INSERT (customer_id, city) VALUES (s.customer_id, s.city);

SELECT * FROM workspace.tg117_0702.customers_upsert_only ORDER BY customer_id;
```

**Expected:** 5 rows. `C2` is still there with an empty city, and `C9`, which never existed, was created.

### Step 3 — Approach 2 · Act on the operation

**Work in** · Notebook · **Cells 03–05**

The merge deletes on `D`, and does not insert a row for a delete of an unknown key. Predict how many rows remain.

1. Run **Cell 03 · Apply CDC with MERGE**

```sql
MERGE INTO workspace.tg117_0702.customers t
USING (
  SELECT * FROM workspace.tg117_0702.events
  QUALIFY ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY seq DESC) = 1
) s
ON t.customer_id = s.customer_id
WHEN MATCHED AND s.op = 'D' THEN DELETE
WHEN MATCHED THEN UPDATE SET t.city = s.city
WHEN NOT MATCHED AND s.op <> 'D' THEN INSERT (customer_id, city) VALUES (s.customer_id, s.city);
```

**Expected:** 1 updated, 1 deleted, 1 inserted.

2. Run **Cell 04 · Read the customers**

```sql
SELECT * FROM workspace.tg117_0702.customers ORDER BY customer_id;
```

**Expected:**

| Customer | Before | Event sequence | After |
|---|---|---|---|
| `C1` | Pune | 1 · update | **Mumbai** |
| `C2` | Delhi | 2 · delete | Removed |
| `C3` | Pune | No event | Pune |
| `C4` | Absent | 3 · insert Chennai → 4 · update Kochi | **Kochi** |
| `C9` | Absent | 5 · delete | Still absent |

3. Run **Cell 03** again, then **Cell 04**.

**Expected:** the same 3 rows. Applying the batch twice does not change the result.

> [!IMPORTANT]
> Keeping only the last event per key is what makes `C4` end in Kochi. Without it, the merge fails because two source rows match one key, or applies an older value.

4. Run **Cell 05 · Compare the two approaches**

```sql
SELECT 'upsert only' AS approach, COUNT(*) AS rows FROM workspace.tg117_0702.customers_upsert_only
UNION ALL
SELECT 'CDC merge', COUNT(*) FROM workspace.tg117_0702.customers;
```

**Expected:** 5 and 3.

<details>
<summary><b>Restart the lab</b></summary>

Run **Cell 01** again. To remove everything, run this cell.

**Cell 06 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS workspace.tg117_0702 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>Events that arrive late</b></summary>

If an older event arrives in a later batch, this merge applies it. Keep the last applied `seq` on each target row and update only when the event's `seq` is larger.

Deleted keys need a marker, called a tombstone, so that an old insert can't bring them back. Lakeflow pipelines handle both with AUTO CDC, shown in Chapter 09.

</details>

<details>
<summary><b>Where CDC events come from</b></summary>

Tools read the database's transaction log, or the database offers a change feed. Lakeflow Connect has CDC connectors for several databases on paid workspaces.

</details>

## Check your understanding

1. Why did the upsert-only approach keep `C2`?
2. What is the job of the `seq` column?
3. Why is there no insert for the delete of `C9`?

## FAQ

<details>
<summary><b>Is a soft delete the same as CDC?</b></summary>

A soft delete sets a flag such as `is_deleted` and keeps the row. It is one way a source can report a delete, and a watermark load can see it.

</details>

## References

- [MERGE INTO](https://docs.databricks.com/aws/en/sql/language-manual/delta-merge-into)
- [Change data capture](https://docs.databricks.com/aws/en/ldp/cdc)

---

**Next** · [07.03 — Change Data Feed](../03_change_data_feed/lesson.md)
