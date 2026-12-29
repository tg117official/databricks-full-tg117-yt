# 04.02 — ACID and CRUD operations

**Free Edition**

## One bad line in a batch of three

A batch of 3 new order lines has one line with quantity 0. A table without rules accepts all 3, and the bad line reaches the sales report. How do you add, change, and remove rows so that a batch either succeeds completely or changes nothing?

| Batch of 3 lines, 1 bad | Rows added | Bad rows in the table |
|---|---:|---:|
| Table without rules | 3 | 1 |
| What EcomSphere wants | 0 | 0 |

## The big picture

A **transaction** is one change that happens as a whole. Delta tables give four guarantees, known as **ACID**.

| Guarantee | Meaning | In this lesson |
|---|---|---|
| **Atomicity** | All of a change is saved, or none of it | A batch with one bad line adds no rows |
| **Consistency** | Saved data obeys the table's rules | A constraint rejects quantity 0 |
| **Isolation** | Readers never see half a change | A query sees the old or the new version |
| **Durability** | A saved change stays saved | It is in the transaction log |

```mermaid
flowchart LR
    B["Batch of rows"] --> C{"All rows obey the rules?"}
    C -->|yes| V["New table version"]
    C -->|no| F["Error, table unchanged"]
```

You add, update, and delete rows, then give the table a rule and try to break it.

**CRUD** is create, read, update, and delete: in SQL, `INSERT`, `SELECT`, `UPDATE`, and `DELETE`.

In Delta, `NOT NULL` and `CHECK` constraints are enforced. Primary and foreign keys in Unity Catalog are information only: they don't block bad rows.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

---

## Exercise

### Step 1 — Create, insert, update, delete

**Work in** · Notebook · **Cells 01–05**

The table starts with 3 order lines. **CRUD** means create, read, update, and delete. Each change makes a new table version.

1. Run **Cell 01**. It creates the table.

**Cell 01 · Create the orders table**

```sql
CREATE SCHEMA IF NOT EXISTS workspace.tg117_0402;

CREATE OR REPLACE TABLE workspace.tg117_0402.orders (
  order_id STRING NOT NULL,
  product STRING,
  quantity INT,
  status STRING
);

INSERT INTO workspace.tg117_0402.orders VALUES
  ('O1', 'Keyboard', 1, 'placed'),
  ('O2', 'Mouse', 2, 'placed'),
  ('O3', 'Monitor', 1, 'placed');
```

2. Run **Cell 02**. It marks order `O1` as shipped.

**Cell 02 · Update one order**

```sql
UPDATE workspace.tg117_0402.orders SET status = 'shipped' WHERE order_id = 'O1';
```

**Expected:** `num_affected_rows` is 1.

3. Run **Cell 03**. It removes order `O2`.

**Cell 03 · Delete one order**

```sql
DELETE FROM workspace.tg117_0402.orders WHERE order_id = 'O2';
```

**Expected:** `num_affected_rows` is 1.

4. Run **Cell 04**. It reads the table.

**Cell 04 · Read the orders**

```sql
SELECT * FROM workspace.tg117_0402.orders ORDER BY order_id;
```

**Expected:** 2 rows: `O1` shipped and `O3` placed.

> [!WARNING]
> `UPDATE` and `DELETE` without `WHERE` change every row. Check the condition with a `SELECT` first.

5. Run **Cell 05**. It lists the changes.

**Cell 05 · Show the history**

```sql
DESCRIBE HISTORY workspace.tg117_0402.orders;
```

**Expected:** an entry for the table creation, one `WRITE`, one `UPDATE`, and one `DELETE`.

### Step 2 — Approach 1: rely on the writer to send good data

**Work in** · Notebook · **Cells 06–07**

The table has `NOT NULL` on `order_id`, but nothing about quantity. You load 3 new lines, one of them with quantity 0.

1. Run **Cell 06**. It inserts the batch and counts bad rows.

**Cell 06 · Insert a batch without a rule**

```sql
INSERT INTO workspace.tg117_0402.orders VALUES
  ('O4', 'Webcam', 1, 'placed'),
  ('O5', 'Headset', 0, 'placed'),
  ('O6', 'Lamp', 3, 'placed');

SELECT COUNT(*) AS rows, COUNT_IF(quantity <= 0) AS bad_rows
FROM workspace.tg117_0402.orders;
```

**Expected:** 5 rows, 1 bad. The write succeeded, so nobody was told.

2. Run **Cell 07**. It removes the whole batch so you can try again.

**Cell 07 · Remove the batch**

```sql
DELETE FROM workspace.tg117_0402.orders WHERE order_id IN ('O4', 'O5', 'O6');
```

### Step 3 — Approach 2: let the table enforce the rule

**Work in** · Notebook · **Cells 08–10**

A **constraint** is a rule stored on the table. It applies to every writer. The table now has 2 rows, and you send the same batch of 3. Predict: how many rows will it have afterwards?

1. Run **Cell 08**. It adds the rule.

**Cell 08 · Add a CHECK constraint**

```sql
ALTER TABLE workspace.tg117_0402.orders
ADD CONSTRAINT positive_quantity CHECK (quantity > 0);
```

2. Run **Cell 09**. It sends the same batch.

**Cell 09 · Send the batch again**

```sql
INSERT INTO workspace.tg117_0402.orders VALUES
  ('O4', 'Webcam', 1, 'placed'),
  ('O5', 'Headset', 0, 'placed'),
  ('O6', 'Lamp', 3, 'placed');
```

**Expected:** an error that names the constraint `positive_quantity` and shows quantity 0.

3. Run **Cell 10**. It counts the table.

**Cell 10 · Count after the rejected write**

```sql
SELECT COUNT(*) AS rows FROM workspace.tg117_0402.orders;
```

**Expected:** 2. The two good lines were not saved either. That is atomicity.

**Check your result.**

| Same batch | Rows added | Error shown |
|---|---:|---|
| Without the constraint | 3 | No |
| With the constraint | 0 | Yes |

A constraint stops bad data but also stops the good rows in the same batch. The Silver layer in Chapter 06 takes the other choice and moves bad rows aside.

<details>
<summary><b>Restart the lab</b></summary>

Run **Cell 01** again to start at Step 1. To remove everything, run this cell.

**Cell 11 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS workspace.tg117_0402 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>Two writers at the same time</b></summary>

Delta does not lock the table. Each writer prepares its files and then tries to commit the next version. If another writer committed first, Delta checks whether the two changes touched the same data. If they did not, the second commit succeeds. If they did, it fails with a concurrent modification error, and the job retries. This is called **optimistic concurrency**.

</details>

<details>
<summary><b>Where atomicity stops</b></summary>

A Delta transaction covers one statement on one table. Two statements are two transactions. If the second fails, the first stays saved, so design each step to be safe to run again.

</details>

## Check your understanding

1. Why did the good lines in Cell 09 not get saved?
2. Which guarantee stops a reader from seeing half an update?
3. What is the difference between `NOT NULL` and `CHECK`?

## FAQ

<details>
<summary><b>Do primary keys stop duplicate rows?</b></summary>

No. On Databricks, primary and foreign keys describe the data but are not enforced. `NOT NULL` and `CHECK` are enforced. Use `MERGE` to avoid duplicates.

</details>

## References

- [ACID guarantees](https://docs.databricks.com/aws/en/lakehouse/acid)
- [Constraints](https://docs.databricks.com/aws/en/tables/constraints)
- [Isolation levels](https://docs.databricks.com/aws/en/optimizations/isolation-level)
