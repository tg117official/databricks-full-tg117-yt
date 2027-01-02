# 06.02 — Change Data Capture

**Free Edition**

## What is Change Data Capture?

A customer is deleted from a shop’s database. If you only look at the rows that are still there, how would you know?

**Change Data Capture (CDC)** solves this by sending a separate **event** for each change, including deletes.

| Term | Meaning | In this lesson |
|---|---|---|
| Event | A record of one change | Customer `C2` was deleted |
| `op` | The kind of change | `I` insert, `U` update, `D` delete |
| `seq` | The order in which changes happened | A higher number is later |
| Event log | The list of events received | The `events` table |
| Target | The current state you keep | The `customers` table |

This lab uses made-up events, each carrying the values of the whole row.

## What if you ignore the kind of change?

The five events cover four customers.

```mermaid
flowchart TD
    A["5 events · 4 keys"] --> B["Latest event for each key"]
    B --> U["Blind upsert · 5 customers"]
    B --> D["MERGE by operation · 3 customers"]
    U --> X["C2 stays and C9 appears"]
    D --> Y["C1, C3 and C4 remain"]
```

A **blind upsert** updates or inserts without reading `op`, so a delete never removes anything.

## Why does the order matter?

`C4` is added in Chennai at `seq` 3 and moves to Kochi at `seq` 4. Keeping the event with the highest `seq` gives **Kochi**, even if the events in this batch arrive in the wrong order.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

Create `lab_0602` in Catalog Explorer before running the first cell. Reserve `tg117_0602` inside it for this exercise.

<details>
<summary><b>Create the lab_0602 catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_0602` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_0602`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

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
CREATE SCHEMA IF NOT EXISTS lab_0602.tg117_0602;

CREATE OR REPLACE TABLE lab_0602.tg117_0602.customers AS
SELECT * FROM VALUES ('C1', 'Pune'), ('C2', 'Delhi'), ('C3', 'Pune') AS t(customer_id, city);

CREATE OR REPLACE TABLE lab_0602.tg117_0602.events AS
SELECT * FROM VALUES
  (1, 'U', 'C1', 'Mumbai'),
  (2, 'D', 'C2', CAST(NULL AS STRING)),
  (3, 'I', 'C4', 'Chennai'),
  (4, 'U', 'C4', 'Kochi'),
  (5, 'D', 'C9', CAST(NULL AS STRING))
AS t(seq, op, customer_id, city);
```

### Step 2 — Treat every event as an upsert

**Work in** · Notebook · **Cell 02**

First, see what goes wrong when `op` is ignored. This runs on a copy, so the real table stays unchanged.

1. Run **Cell 02 · Upsert without reading the operation**

```sql
CREATE OR REPLACE TABLE lab_0602.tg117_0602.customers_upsert_only AS
SELECT * FROM lab_0602.tg117_0602.customers;

MERGE INTO lab_0602.tg117_0602.customers_upsert_only t
USING (
  SELECT * FROM lab_0602.tg117_0602.events
  QUALIFY ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY seq DESC) = 1
) s
ON t.customer_id = s.customer_id
WHEN MATCHED THEN UPDATE SET t.city = s.city
WHEN NOT MATCHED THEN INSERT (customer_id, city) VALUES (s.customer_id, s.city);

SELECT * FROM lab_0602.tg117_0602.customers_upsert_only ORDER BY customer_id;
```

**Expected:** 5 rows. `C2` is still there with an empty city, and `C9`, which never existed, was created.

### Step 3 — Act on the operation

**Work in** · Notebook · **Cells 03–05**

Now the merge reads `op`. It deletes the row for a `D`, and doesn't insert anything for a delete of an unknown key. How many rows will remain?

1. Run **Cell 03 · Apply CDC with MERGE**

```sql
MERGE INTO lab_0602.tg117_0602.customers t
USING (
  SELECT * FROM lab_0602.tg117_0602.events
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
SELECT * FROM lab_0602.tg117_0602.customers ORDER BY customer_id;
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
SELECT 'upsert only' AS approach, COUNT(*) AS rows FROM lab_0602.tg117_0602.customers_upsert_only
UNION ALL
SELECT 'CDC merge', COUNT(*) FROM lab_0602.tg117_0602.customers;
```

**Expected:** 5 and 3.

<details>
<summary><b>Restart the lab</b></summary>

Run **Cell 01** again. To remove everything, run this cell.

**Cell 06 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS lab_0602.tg117_0602 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>Events that arrive late</b></summary>

If an older event arrives in a later batch, this merge applies it. Keep the last applied `seq` on each target row and update only when the event's `seq` is larger.

Deleted keys need a marker, called a tombstone, so that an old insert can't bring them back. Lakeflow pipelines handle both with AUTO CDC.

</details>

<details>
<summary><b>Where CDC events come from</b></summary>

Tools read the database's transaction log, or the database offers a change feed. Lakeflow Connect has CDC connectors for several databases on paid workspaces.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. Why did the upsert-only approach keep `C2`?
2. What is the job of the `seq` column?
3. Why is there no insert for the delete of `C9`?

</details>

<details>
<summary><b>Is a soft delete the same as CDC?</b></summary>

A soft delete sets a flag such as `is_deleted` and keeps the row. It is one way a source can report a delete, and a watermark load can see it.

</details>

## References

- [MERGE INTO](https://docs.databricks.com/aws/en/sql/language-manual/delta-merge-into)
- [Change data capture](https://docs.databricks.com/aws/en/ldp/cdc)

---

[Course map](../../../README.md) · **Next** · [06.03 — Change Data Feed](../03_change_data_feed/lesson.md)
