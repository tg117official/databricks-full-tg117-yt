# 04.02 — ACID and CRUD operations

**Free Edition**

## What does ACID mean?

Suppose you load three order lines and one of them has a quantity of **0**. Should the table keep the two good lines, or none of them?

A Delta table treats one write as a **transaction**, which is a change that succeeds or fails as a whole. Transactions come with four guarantees, known as **ACID**.

| Guarantee | In plain words | In this lesson |
|---|---|---|
| **Atomicity** | All of a change is saved, or none of it | A batch with one bad line adds no rows |
| **Consistency** | Saved data follows the table’s rules | A rule rejects quantity 0 |
| **Isolation** | Readers never see half a change | A query sees the old or the new version |
| **Durability** | A saved change survives a restart | The data files and transaction log remain |

You’ll also use the four everyday actions on data, known as **CRUD**.

| CRUD action | SQL command |
|---|---|
| Create | `INSERT` |
| Read | `SELECT` |
| Update | `UPDATE` |
| Delete | `DELETE` |

## What happens to a bad batch?

A **constraint** is a rule stored on the table, such as “quantity must be above 0”. Without it, the bad line gets in. With it, the whole batch is turned away.

```mermaid
flowchart TD
    B["O4 · 1, O5 · 0, O6 · 3"] --> A["No quantity rule"]
    B --> C["CHECK quantity > 0"]
    A --> V["2 + 3 = 5 rows"]
    C --> F["O5 fails · still 2 rows"]
```

| Batch of 3 lines, 1 bad | Rows added | Bad rows in the table |
|---|---:|---:|
| Table without rules | 3 | 1 |
| Table with a positive quantity rule | 0 | 0 |

The rejected batch shows **atomicity** and **consistency** at work.

Delta enforces `NOT NULL` and `CHECK` constraints. Primary and foreign keys in Unity Catalog are information only. They don’t block bad rows.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

Create `lab_0402` in Catalog Explorer before running the first cell. Reserve `tg117_0402` inside it for this exercise.

<details>
<summary><b>Create the lab_0402 catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_0402` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_0402`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

## Exercise

### Step 1 — Create, insert, update, delete

**Work in** · Notebook · **Cells 01–05**

Each change creates a Delta version. Follow the three orders through Cells 01–04.

| Order | After insert | After update | After delete |
|---|---|---|---|
| `O1` | placed | **shipped** | shipped |
| `O2` | placed | placed | **Removed** |
| `O3` | placed | placed | placed |

1. Run **Cell 01 · Create the orders table**

```sql
CREATE SCHEMA IF NOT EXISTS lab_0402.tg117_0402;

CREATE OR REPLACE TABLE lab_0402.tg117_0402.orders (
  order_id STRING NOT NULL,
  product STRING,
  quantity INT,
  status STRING
);

INSERT INTO lab_0402.tg117_0402.orders VALUES
  ('O1', 'Keyboard', 1, 'placed'),
  ('O2', 'Mouse', 2, 'placed'),
  ('O3', 'Monitor', 1, 'placed');
```

2. Run **Cell 02**. It marks order `O1` as shipped.

**Cell 02 · Update one order**

```sql
UPDATE lab_0402.tg117_0402.orders SET status = 'shipped' WHERE order_id = 'O1';
```

**Expected:** `num_affected_rows` is 1.

3. Run **Cell 03**. It removes order `O2`.

**Cell 03 · Delete one order**

```sql
DELETE FROM lab_0402.tg117_0402.orders WHERE order_id = 'O2';
```

**Expected:** `num_affected_rows` is 1.

4. Run **Cell 04 · Read the orders**

```sql
SELECT * FROM lab_0402.tg117_0402.orders ORDER BY order_id;
```

**Expected:** 2 rows: `O1` shipped and `O3` placed.

> [!WARNING]
> `UPDATE` and `DELETE` without `WHERE` change every row. Check the condition with a `SELECT` first.

5. Run **Cell 05 · Show the history**

```sql
DESCRIBE HISTORY lab_0402.tg117_0402.orders;
```

**Expected:** an entry for the table creation, one `WRITE`, one `UPDATE`, and one `DELETE`.

### Step 2 — Rely on the writer to send good data

**Work in** · Notebook · **Cells 06–07**

The table has `NOT NULL` on `order_id`, but nothing about quantity. You load 3 new lines, one of them with quantity 0.

1. Run **Cell 06 · Insert a batch without a rule**

```sql
INSERT INTO lab_0402.tg117_0402.orders VALUES
  ('O4', 'Webcam', 1, 'placed'),
  ('O5', 'Headset', 0, 'placed'),
  ('O6', 'Lamp', 3, 'placed');

SELECT COUNT(*) AS rows, COUNT_IF(quantity <= 0) AS bad_rows
FROM lab_0402.tg117_0402.orders;
```

**Expected:** 5 rows, 1 bad. The write succeeded, so nobody was told.

2. Run **Cell 07**. It removes the whole batch so you can try again.

**Cell 07 · Remove the batch**

```sql
DELETE FROM lab_0402.tg117_0402.orders WHERE order_id IN ('O4', 'O5', 'O6');
```

### Step 3 — Let the table enforce the rule

**Work in** · Notebook · **Cells 08–10**

The constraint applies to everyone who writes to the table. Cell 07 removed the test batch. The table is back to 2 rows before you send the same batch of 3. Predict: how many rows will it have afterwards?

1. Run **Cell 08 · Add a CHECK constraint**

```sql
ALTER TABLE lab_0402.tg117_0402.orders
ADD CONSTRAINT positive_quantity CHECK (quantity > 0);
```

2. Run **Cell 09**. Expect the quantity check to reject the entire batch.

**Cell 09 · Send the batch again**

```sql
INSERT INTO lab_0402.tg117_0402.orders VALUES
  ('O4', 'Webcam', 1, 'placed'),
  ('O5', 'Headset', 0, 'placed'),
  ('O6', 'Lamp', 3, 'placed');
```

**Expected:** an error that names the constraint `positive_quantity` and shows quantity 0.

3. Run **Cell 10 · Count after the rejected write**

```sql
SELECT COUNT(*) AS rows FROM lab_0402.tg117_0402.orders;
```

**Expected:** 2. The two good lines were not saved either. That is atomicity.

**Check your result.**

| Same batch | Rows added | Error shown |
|---|---:|---|
| Without the constraint | 3 | No |
| With the constraint | 0 | Yes |

A constraint stops bad data but also stops the good rows in the same batch. To keep valid rows, filter the batch first and save rejected rows separately.

<details>
<summary><b>Restart the lab</b></summary>

Run **Cell 01** again to start at Step 1. To remove everything, run this cell.

**Cell 11 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS lab_0402.tg117_0402 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>Two writers at the same time</b></summary>

Each writer prepares files, then tries to commit. Delta checks for conflicts with changes committed in the meantime. Compatible writes can both succeed.

A conflict can raise a concurrent modification error. The job can retry the change. This is **optimistic concurrency**.

</details>

<details>
<summary><b>Where atomicity stops</b></summary>

In this exercise, each statement commits separately. If the second fails, the first stays saved, so design each step to be safe to run again.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. Why did the good lines in Cell 09 not get saved?
2. Which guarantee stops a reader from seeing half an update?
3. What is the difference between `NOT NULL` and `CHECK`?

</details>

<details>
<summary><b>Do primary keys stop duplicate rows?</b></summary>

No. On Databricks, primary and foreign keys describe the data but are not enforced. `NOT NULL` and `CHECK` are enforced. Use `MERGE` to avoid duplicates.

</details>

## References

- [ACID guarantees](https://docs.databricks.com/aws/en/lakehouse/acid)
- [Constraints](https://docs.databricks.com/aws/en/tables/constraints)
- [Isolation levels](https://docs.databricks.com/aws/en/optimizations/isolation-level)

---

[Course map](../../../README.md) · **Next** · [04.03 — History and time travel](../03_history_and_time_travel/lesson.md)
