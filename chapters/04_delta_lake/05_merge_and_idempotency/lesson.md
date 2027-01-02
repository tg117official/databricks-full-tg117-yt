# 04.05 — MERGE and idempotency

**Free Edition**

## What does MERGE do?

A batch says that order `O2` has shipped and order `O4` is new. If you simply add both rows, `O2` is now in the table twice. Run the job again and you get even more copies.

**`MERGE`** compares incoming rows with the rows already saved. It can update the ones that match and insert the ones that are new. That pattern is called an **upsert**.

| Term | Meaning | In this lesson |
|---|---|---|
| Source | The incoming rows | `updates` |
| Target | The table being changed | `orders` |
| Key | The value used to match rows | `order_id` |
| Idempotent | Running it again leaves the same result | A retry adds no rows |

## What happens when the same batch runs twice?

![Append stores O2 three times and O4 twice. The guarded MERGE keeps one row for each of four order IDs.](assets/retry-rows.svg)

The table starts with three orders, and only four should exist afterwards.

| Method | Start → first run → retry |
|---|---|
| Append | **3 → 5 → 7** rows |
| `MERGE` in this lab | **3 → 4 → 4** rows |

## How does MERGE decide?

```mermaid
flowchart TD
    M{"Does order_id exist?"} -->|O2 matches| N{"Is it newer?"}
    M -->|O4 has no match| I["Insert O4"]
    N -->|2 Dec after 1 Dec| U["Update O2 to shipped"]
    N -->|Same date on retry| K["Keep current row"]
```

Two things make this merge safe to repeat. The batch has one change for each key, and a row is updated only when the incoming one is newer. A `MERGE` can also delete matched rows.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

Create `lab_0405` in Catalog Explorer before running the first cell. Reserve `tg117_0405` inside it for this exercise.

<details>
<summary><b>Create the lab_0405 catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_0405` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_0405`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

## Exercise

### Step 1 — Append the batch

**Work in** · Notebook · **Cells 01–02**

The table has 3 orders. The batch says that `O2` is now shipped and that `O4` is new.

| Source row | In the target? | Should happen |
|---|---|---|
| `O2`, shipped, 2 Dec | Yes, `placed` on 1 Dec | Update |
| `O4`, placed, 2 Dec | No | Insert |

1. Run **Cell 01 · Create the target and source tables**

```sql
CREATE SCHEMA IF NOT EXISTS lab_0405.tg117_0405;

CREATE OR REPLACE TABLE lab_0405.tg117_0405.orders AS
SELECT * FROM VALUES
  ('O1', 'shipped', DATE'2026-12-01'),
  ('O2', 'placed',  DATE'2026-12-01'),
  ('O3', 'placed',  DATE'2026-12-01')
AS t(order_id, status, updated_at);

CREATE OR REPLACE TABLE lab_0405.tg117_0405.updates AS
SELECT * FROM VALUES
  ('O2', 'shipped', DATE'2026-12-02'),
  ('O4', 'placed',  DATE'2026-12-02')
AS t(order_id, status, updated_at);
```

2. Run **Cell 02**. It appends the batch to a copy of the target, twice.

**Cell 02 · Append the batch twice**

```sql
CREATE OR REPLACE TABLE lab_0405.tg117_0405.orders_appended AS
SELECT * FROM lab_0405.tg117_0405.orders;

INSERT INTO lab_0405.tg117_0405.orders_appended SELECT * FROM lab_0405.tg117_0405.updates;
INSERT INTO lab_0405.tg117_0405.orders_appended SELECT * FROM lab_0405.tg117_0405.updates;

SELECT COUNT(*) AS rows, COUNT(DISTINCT order_id) AS orders
FROM lab_0405.tg117_0405.orders_appended;
```

**Expected:** 7 rows for 4 orders. `O2` now appears three times with two different statuses.

### Step 2 — Merge on the key

**Work in** · Notebook · **Cells 03–05**

The merge matches on `order_id`. It updates a row only when the source row is newer, and inserts one when there is no match. How many rows will it update and insert?

1. Run **Cell 03 · Merge the batch**

```sql
MERGE INTO lab_0405.tg117_0405.orders AS t
USING lab_0405.tg117_0405.updates AS s
ON t.order_id = s.order_id
WHEN MATCHED AND s.updated_at > t.updated_at THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;
```

**Expected:** `num_updated_rows` is 1 and `num_inserted_rows` is 1.

2. Run **Cell 04 · Read the orders**

```sql
SELECT * FROM lab_0405.tg117_0405.orders ORDER BY order_id;
```

**Expected:**

| Order | Before | After |
|---|---|---|
| `O1` | shipped, 1 Dec | Unchanged |
| `O2` | placed, 1 Dec | shipped, 2 Dec |
| `O3` | placed, 1 Dec | Unchanged |
| `O4` | Not present | placed, 2 Dec |

3. Run **Cell 05 · Run the same merge again**

```sql
MERGE INTO lab_0405.tg117_0405.orders AS t
USING lab_0405.tg117_0405.updates AS s
ON t.order_id = s.order_id
WHEN MATCHED AND s.updated_at > t.updated_at THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;
```

**Expected:** 0 rows updated and 0 inserted. `O2` in the target already has 2 Dec, so the source is not newer.

### Step 3 — Handle two changes for one key

**Work in** · Notebook · **Cells 06–08**

`O3` shipped on 3 Dec and was cancelled on 4 Dec. Both changes arrive together. **The first merge here should fail** because two source rows match one target. The next query keeps the latest change.

1. Run **Cell 06 · Merge a batch with a repeated key**

```sql
INSERT OVERWRITE lab_0405.tg117_0405.updates VALUES
  ('O3', 'shipped',   DATE'2026-12-03'),
  ('O3', 'cancelled', DATE'2026-12-04');

MERGE INTO lab_0405.tg117_0405.orders AS t
USING lab_0405.tg117_0405.updates AS s
ON t.order_id = s.order_id
WHEN MATCHED AND s.updated_at > t.updated_at THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;
```

**Expected:** an error saying that multiple source rows matched one target row. Delta can't know which one should win.

2. Run **Cell 07**. It keeps the newest change for each order, then merges.

**Cell 07 · Keep the latest change, then merge**

```sql
MERGE INTO lab_0405.tg117_0405.orders AS t
USING (
  SELECT * FROM lab_0405.tg117_0405.updates
  QUALIFY ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY updated_at DESC) = 1
) AS s
ON t.order_id = s.order_id
WHEN MATCHED AND s.updated_at > t.updated_at THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;
```

**Expected:** 1 row updated.

`QUALIFY` filters on the result of a window function; here it keeps row number 1 of each order.

3. Run **Cell 08 · Check one row per order**

```sql
SELECT COUNT(*) AS rows, COUNT(DISTINCT order_id) AS orders,
       MAX(CASE WHEN order_id = 'O3' THEN status END) AS o3_status
FROM lab_0405.tg117_0405.orders;
```

**Expected:** 4 rows, 4 orders, `O3` is `cancelled`.

<details>
<summary><b>Restart the lab</b></summary>

Run **Cell 01** again. To remove everything, run this cell.

**Cell 09 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS lab_0405.tg117_0405 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>Late data and the newer-than condition</b></summary>

Without `s.updated_at > t.updated_at`, an old file that is replayed would overwrite newer values with older ones. The condition protects the target from late and repeated data. It needs a column that always increases for each change to a key.

</details>

<details>
<summary><b>Deletes and new columns in MERGE</b></summary>

A merge can also delete: `WHEN MATCHED AND s.op = 'delete' THEN DELETE`. To let a merge add new source columns to the target, write `MERGE WITH SCHEMA EVOLUTION INTO`.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. Why did the second merge change nothing?
2. What goes wrong if two source rows share a key?
3. Does `MERGE` remove duplicates that are already in the target?

</details>

<details>
<summary><b>Is every MERGE idempotent?</b></summary>

No. A merge that adds to a value, such as `SET t.total = t.total + s.amount`, gives a new result on each run. Set values from the source, and match on a real key.

</details>

## References

- [Upsert with MERGE](https://docs.databricks.com/aws/en/delta/merge)
- [MERGE INTO](https://docs.databricks.com/aws/en/sql/language-manual/delta-merge-into)

---

[Course map](../../../README.md) · **Next** · [04.06 — VACUUM and retention](../06_vacuum_and_retention/lesson.md)
