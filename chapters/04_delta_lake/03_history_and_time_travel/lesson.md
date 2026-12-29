# 04.03 — History and time travel

**Free Edition**

## A DELETE without a WHERE

Someone meant to delete one cancelled order and deleted all 5 orders. The table is empty, and the reports show 0 revenue instead of 15,000. How do you get the data back without asking the source to send it again?

| Moment | Orders | Total amount |
|---|---:|---:|
| Before the mistake | 5 | 15,000 |
| After `DELETE` with no `WHERE` | 0 | 0 |

## The big picture

Every change to a Delta table creates a new **version**. **Table history** lists the versions, **time travel** reads an old one, and **`RESTORE`** makes an old one current again.

```mermaid
flowchart LR
    V0["Version 0: 5 orders"] --> V1["Version 1: one order shipped"] --> V2["Version 2: all deleted"] --> V3["Version 3: restored from 1"]
```

| Action | Changes the table? |
|---|---|
| `DESCRIBE HISTORY` | No |
| `SELECT ... VERSION AS OF` | No |
| `RESTORE` | Yes, adds a new version |

You make the mistake on purpose, find the last good version, check it, and restore it.

> [!NOTE]
> `RESTORE` puts the whole table back, so it also undoes good changes made after that version. To bring back a few rows, read them from the old version and insert them. History is limited by retention, so it isn't a backup.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

---

## Exercise

### Step 1 — Build some history

**Work in** · Notebook · **Cells 01–04**

The table starts with 5 orders worth 15,000. One normal update follows, then the mistake.

1. Run **Cell 01**. It creates the table with 5 orders.

**Cell 01 · Create the orders table**

```sql
CREATE SCHEMA IF NOT EXISTS workspace.tg117_0403;

CREATE OR REPLACE TABLE workspace.tg117_0403.orders AS
SELECT * FROM VALUES
  ('O1', 1000, 'placed'),
  ('O2', 2000, 'placed'),
  ('O3', 3000, 'cancelled'),
  ('O4', 4000, 'placed'),
  ('O5', 5000, 'placed')
AS t(order_id, amount, status);
```

2. Run **Cell 02**. It marks order `O1` as shipped.

**Cell 02 · Ship one order**

```sql
UPDATE workspace.tg117_0403.orders SET status = 'shipped' WHERE order_id = 'O1';
```

3. Run **Cell 03**. This is the mistake: the `WHERE` line is missing.

**Cell 03 · Delete every order by mistake**

```sql
DELETE FROM workspace.tg117_0403.orders;
```

4. Run **Cell 04**. It counts what is left.

**Cell 04 · Check the damage**

```sql
SELECT COUNT(*) AS orders, COALESCE(SUM(amount), 0) AS total
FROM workspace.tg117_0403.orders;
```

**Expected:** 0 orders, total 0.

### Step 2 — Find the last good version

**Work in** · Notebook · **Cells 05–06**

The goal is the version just before the delete. It must include the shipped update, which was correct.

1. Run **Cell 05**. It lists the versions.

**Cell 05 · Show the history**

```sql
DESCRIBE HISTORY workspace.tg117_0403.orders;
```

**Expected:** the newest row is `DELETE`. Below it is `UPDATE`, and below that the table creation. The `userName` and `timestamp` columns show who did it and when.

2. Run **Cell 06**. It picks the version just before the delete and reads it.

**Cell 06 · Read the version before the delete**

```python
history = spark.sql("DESCRIBE HISTORY workspace.tg117_0403.orders")
delete_version = history.where("operation = 'DELETE'").agg({"version": "max"}).first()[0]
good_version = delete_version - 1
print("good version:", good_version)

display(spark.sql(f"SELECT * FROM workspace.tg117_0403.orders VERSION AS OF {good_version} ORDER BY order_id"))
```

**Expected:** 5 orders, with `O1` shown as `shipped`. In a new table the good version is 1.

> [!TIP]
> Read an old version before you restore it. Reading changes nothing, so you can try several.

### Step 3 — Restore the table

**Work in** · Notebook · **Cells 07–09**

`RESTORE` makes the good version current. Predict: will the history get shorter or longer?

1. Run **Cell 07**. It restores the table.

**Cell 07 · Restore the good version**

```python
display(spark.sql(f"RESTORE TABLE workspace.tg117_0403.orders TO VERSION AS OF {good_version}"))
```

2. Run **Cell 08**. It counts the restored table.

**Cell 08 · Check the restored data**

```sql
SELECT COUNT(*) AS orders, SUM(amount) AS total
FROM workspace.tg117_0403.orders;
```

**Expected:** 5 orders, total 15,000.

3. Run **Cell 09**. It shows the history again.

**Cell 09 · Show the history after the restore**

```sql
DESCRIBE HISTORY workspace.tg117_0403.orders;
```

**Expected:** a new `RESTORE` row at the top. The `DELETE` is still listed: history is not rewritten.

### Step 4 — Read by time

**Work in** · Notebook · **Cell 10**

People usually remember a time, not a version number. You can ask for the table as it was at a moment.

1. Run **Cell 10**. It reads the table as of the moment the good version was saved.

**Cell 10 · Read the table by timestamp**

```python
good_time = history.where(f"version = {good_version}").selectExpr("CAST(timestamp AS STRING)").first()[0]
display(spark.sql(f"SELECT COUNT(*) AS orders FROM workspace.tg117_0403.orders TIMESTAMP AS OF '{good_time}'"))
```

**Expected:** 5.

> [!IMPORTANT]
> Time travel is not a backup. By default, old data files are kept for 7 days. On Databricks Runtime 18.0 and above, a query for a version older than that is blocked, even though the history still lists it.

<details>
<summary><b>Restart the lab</b></summary>

Run **Cell 01** again. The new table content gets a new version, so the history keeps growing. For a clean history, run this cell first.

**Cell 11 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS workspace.tg117_0403 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>Recover only some rows</b></summary>

`RESTORE` replaces the whole table, including correct changes made after the version you restore. If other writers have added good data since the mistake, insert only the lost rows from the old version:

```sql
INSERT INTO workspace.tg117_0403.orders
SELECT * FROM workspace.tg117_0403.orders VERSION AS OF 1
WHERE order_id NOT IN (SELECT order_id FROM workspace.tg117_0403.orders);
```

</details>

## Check your understanding

1. Why read an old version before restoring it?
2. Does `RESTORE` delete the history of the mistake?
3. What limits how far back you can travel?

## FAQ

<details>
<summary><b>Is the log kept for the same time as the data files?</b></summary>

No. The history log is kept for 30 days by default and data files for 7 days. Chapter 04.06 explains both settings.

</details>

## References

- [Table history and time travel](https://docs.databricks.com/aws/en/delta/history)
- [RESTORE](https://docs.databricks.com/aws/en/sql/language-manual/delta-restore)
