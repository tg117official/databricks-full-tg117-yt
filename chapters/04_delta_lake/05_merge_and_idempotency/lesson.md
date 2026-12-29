# 04.05 — MERGE and idempotency

**Free Edition**

## The retry that doubled the orders

A daily batch holds 1 changed order and 1 new order. Appending it gives 5 rows where 4 are expected, and a retry gives 7. How do you apply a batch so that running it once or five times leaves the same table?

| Orders table | Rows |
|---|---:|
| Before the batch | 3 |
| Correct result | 4 |
| After one append | 5 |
| After the job retries | 7 |

## The big picture

**`MERGE`** compares a batch (the **source**) with a table (the **target**) on a key. An **upsert** updates a row that matches and inserts a row that does not. An operation is **idempotent** when repeating it gives the same result.

```mermaid
flowchart LR
    S["Source batch"] --> M{"order_id in target?"}
    M -->|yes, and newer| U["Update"]
    M -->|no| I["Insert"]
    M -->|yes, not newer| N["Do nothing"]
```

| Data | One row represents | Why it exists |
|---|---|---|
| `orders` (target) | The latest state of one order | Reports read it |
| `updates` (source) | One change received today | Input to the merge |

| Term | Meaning |
|---|---|
| **Matched** | A source row whose key exists in the target: update or delete it |
| **Not matched** | A source row with a new key: insert it |

`MERGE` is not idempotent by itself. Your key and conditions make it so: the source needs one row for each key, and an update should apply only when the change is newer.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

---

## Exercise

### Step 1 — Approach 1: append the batch

**Work in** · Notebook · **Cells 01–02**

The table has 3 orders. The batch says that `O2` is now shipped and that `O4` is new.

| Source row | In the target? | Should happen |
|---|---|---|
| `O2`, shipped, 2 Dec | Yes, `placed` on 1 Dec | Update |
| `O4`, placed, 2 Dec | No | Insert |

1. Run **Cell 01**. It creates the target and the source.

**Cell 01 · Create the target and source tables**

```sql
CREATE SCHEMA IF NOT EXISTS workspace.tg117_0405;

CREATE OR REPLACE TABLE workspace.tg117_0405.orders AS
SELECT * FROM VALUES
  ('O1', 'shipped', DATE'2026-12-01'),
  ('O2', 'placed',  DATE'2026-12-01'),
  ('O3', 'placed',  DATE'2026-12-01')
AS t(order_id, status, updated_at);

CREATE OR REPLACE TABLE workspace.tg117_0405.updates AS
SELECT * FROM VALUES
  ('O2', 'shipped', DATE'2026-12-02'),
  ('O4', 'placed',  DATE'2026-12-02')
AS t(order_id, status, updated_at);
```

2. Run **Cell 02**. It appends the batch to a copy of the target, twice.

**Cell 02 · Append the batch twice**

```sql
CREATE OR REPLACE TABLE workspace.tg117_0405.orders_appended AS
SELECT * FROM workspace.tg117_0405.orders;

INSERT INTO workspace.tg117_0405.orders_appended SELECT * FROM workspace.tg117_0405.updates;
INSERT INTO workspace.tg117_0405.orders_appended SELECT * FROM workspace.tg117_0405.updates;

SELECT COUNT(*) AS rows, COUNT(DISTINCT order_id) AS orders
FROM workspace.tg117_0405.orders_appended;
```

**Expected:** 7 rows for 4 orders. `O2` now appears three times with two different statuses.

### Step 2 — Approach 2: merge on the key

**Work in** · Notebook · **Cells 03–05**

The merge matches on `order_id`. It updates only when the source row is newer, and inserts when there is no match. Predict: how many rows will it update and insert?

1. Run **Cell 03**. It merges the batch.

**Cell 03 · Merge the batch**

```sql
MERGE INTO workspace.tg117_0405.orders AS t
USING workspace.tg117_0405.updates AS s
ON t.order_id = s.order_id
WHEN MATCHED AND s.updated_at > t.updated_at THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;
```

**Expected:** `num_updated_rows` is 1 and `num_inserted_rows` is 1.

2. Run **Cell 04**. It reads the target.

**Cell 04 · Read the orders**

```sql
SELECT * FROM workspace.tg117_0405.orders ORDER BY order_id;
```

**Expected:**

| Order | Before | After |
|---|---|---|
| `O1` | shipped, 1 Dec | Unchanged |
| `O2` | placed, 1 Dec | shipped, 2 Dec |
| `O3` | placed, 1 Dec | Unchanged |
| `O4` | Not present | placed, 2 Dec |

3. Run **Cell 05**. It runs the same merge again, as a retry would.

**Cell 05 · Run the same merge again**

```sql
MERGE INTO workspace.tg117_0405.orders AS t
USING workspace.tg117_0405.updates AS s
ON t.order_id = s.order_id
WHEN MATCHED AND s.updated_at > t.updated_at THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;
```

**Expected:** 0 rows updated and 0 inserted. `O2` in the target already has 2 Dec, so the source is not newer.

### Step 3 — Handle two changes for one key

**Work in** · Notebook · **Cells 06–08**

A real batch can hold two changes for the same order. `O3` was shipped on 3 Dec and cancelled on 4 Dec, and both changes arrive together.

1. Run **Cell 06**. It adds both changes to the source and merges.

**Cell 06 · Merge a batch with a repeated key**

```sql
INSERT OVERWRITE workspace.tg117_0405.updates VALUES
  ('O3', 'shipped',   DATE'2026-12-03'),
  ('O3', 'cancelled', DATE'2026-12-04');

MERGE INTO workspace.tg117_0405.orders AS t
USING workspace.tg117_0405.updates AS s
ON t.order_id = s.order_id
WHEN MATCHED AND s.updated_at > t.updated_at THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;
```

**Expected:** an error saying that multiple source rows matched one target row. Delta can't know which one should win.

2. Run **Cell 07**. It keeps the newest change for each order, then merges.

**Cell 07 · Keep the latest change, then merge**

```sql
MERGE INTO workspace.tg117_0405.orders AS t
USING (
  SELECT * FROM workspace.tg117_0405.updates
  QUALIFY ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY updated_at DESC) = 1
) AS s
ON t.order_id = s.order_id
WHEN MATCHED AND s.updated_at > t.updated_at THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;
```

**Expected:** 1 row updated.

`QUALIFY` filters on the result of a window function; here it keeps row number 1 of each order.

3. Run **Cell 08**. It checks the key and the status.

**Cell 08 · Check one row per order**

```sql
SELECT COUNT(*) AS rows, COUNT(DISTINCT order_id) AS orders,
       MAX(CASE WHEN order_id = 'O3' THEN status END) AS o3_status
FROM workspace.tg117_0405.orders;
```

**Expected:** 4 rows, 4 orders, `O3` is `cancelled`.

<details>
<summary><b>Restart the lab</b></summary>

Run **Cell 01** again. To remove everything, run this cell.

**Cell 09 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS workspace.tg117_0405 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>Late data and the newer-than condition</b></summary>

Without `s.updated_at > t.updated_at`, an old file that is replayed would overwrite newer values with older ones. The condition protects the target from late and repeated data. It needs a column that always increases for each change to a key.

</details>

<details>
<summary><b>Deletes and new columns in MERGE</b></summary>

A merge can also delete: `WHEN MATCHED AND s.op = 'delete' THEN DELETE`. To let a merge add new source columns to the target, write `MERGE WITH SCHEMA EVOLUTION INTO`. Chapter 07 applies deletes.

</details>

## Check your understanding

1. Why did the second merge change nothing?
2. What goes wrong if two source rows share a key?
3. Does `MERGE` remove duplicates that are already in the target?

## FAQ

<details>
<summary><b>Is every MERGE idempotent?</b></summary>

No. A merge that adds to a value, such as `SET t.total = t.total + s.amount`, gives a new result on each run. Set values from the source, and match on a real key.

</details>

## References

- [Upsert with MERGE](https://docs.databricks.com/aws/en/delta/merge)
- [MERGE INTO](https://docs.databricks.com/aws/en/sql/language-manual/delta-merge-into)
