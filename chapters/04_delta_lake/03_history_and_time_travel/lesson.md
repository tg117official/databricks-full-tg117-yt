# 04.03 — History and time travel

**Free Edition**

## What is time travel?

Imagine someone runs a `DELETE` and forgets the `WHERE` clause. Every order is gone. You want the table back as it was a minute earlier.

A Delta table keeps a numbered **version** for each change. **Time travel** means reading the table as it was at an earlier version or time.

| If you want to… | Use | Does it change current data? |
|---|---|---|
| See who changed the table and when | `DESCRIBE HISTORY` | No |
| Look at an earlier version | `SELECT ... VERSION AS OF` | No |
| Make an earlier version current again | `RESTORE` | Yes, it writes a new version |

## Which version should you go back to?

A table starts with five orders worth **15,000**. One order is marked as shipped, then all five are deleted by mistake.

```mermaid
flowchart TD
    A["V0 · 5 orders · 15,000"] -->|Ship O1| B["V1 · 5 orders · 15,000"]
    B -->|Delete all| C["V2 · 0 orders · 0"]
    C -->|RESTORE| D["V3 · 5 orders · 15,000"]
    B -. "Use V1 data" .-> D
```

V0 and V1 have the same total. Only **V1** also has the shipping update, so that’s the one you want. These version numbers assume a new table.

> [!NOTE]
> A restore replaces the whole table. If there are later changes you want to keep, read the lost rows from an earlier version and insert just those rows.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

Create `lab_0403` in Catalog Explorer before running the first cell. Reserve `tg117_0403` inside it for this exercise.

<details>
<summary><b>Create the lab_0403 catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_0403` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_0403`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

## Exercise

### Step 1 — Build some history

**Work in** · Notebook · **Cells 01–04**

The table starts with 5 orders worth 15,000. One normal update follows, then the mistake.

1. Run **Cell 01 · Create the orders table**

```sql
CREATE SCHEMA IF NOT EXISTS lab_0403.tg117_0403;

CREATE OR REPLACE TABLE lab_0403.tg117_0403.orders AS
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
UPDATE lab_0403.tg117_0403.orders SET status = 'shipped' WHERE order_id = 'O1';
```

> [!WARNING]
> Cell 03 deliberately omits `WHERE`. Check that the target is the disposable lab table before you run it.

3. Run **Cell 03 · Delete every order by mistake**

```sql
DELETE FROM lab_0403.tg117_0403.orders;
```

4. Run **Cell 04 · Check the damage**

```sql
SELECT COUNT(*) AS orders, COALESCE(SUM(amount), 0) AS total
FROM lab_0403.tg117_0403.orders;
```

**Expected:** 0 orders, total 0.

### Step 2 — Find the last good version

**Work in** · Notebook · **Cells 05–06**

The goal is the version just before the delete. It must include the shipped update, which was correct.

1. Run **Cell 05 · Show the history**

```sql
DESCRIBE HISTORY lab_0403.tg117_0403.orders;
```

**Expected:** the newest row is `DELETE`. Below it is `UPDATE`, and below that the table creation. The `userName` and `timestamp` columns show who did it and when.

2. Run **Cell 06**. It picks the version just before the delete and reads it.

**Cell 06 · Read the version before the delete**

```python
history = spark.sql("DESCRIBE HISTORY lab_0403.tg117_0403.orders")
delete_version = history.where("operation = 'DELETE'").agg({"version": "max"}).first()[0]
good_version = delete_version - 1
print("good version:", good_version)

display(spark.sql(f"SELECT * FROM lab_0403.tg117_0403.orders VERSION AS OF {good_version} ORDER BY order_id"))
```

**Expected:** 5 orders, with `O1` shown as `shipped`. In a new table the good version is 1.

> [!TIP]
> Read an old version before you restore it. Reading changes nothing, so you can try several.

### Step 3 — Restore the table

**Work in** · Notebook · **Cells 07–09**

`RESTORE` makes the good version current again. Will the history get shorter or longer?

1. Run **Cell 07 · Restore the good version**

```python
display(spark.sql(f"RESTORE TABLE lab_0403.tg117_0403.orders TO VERSION AS OF {good_version}"))
```

2. Run **Cell 08 · Check the restored data**

```sql
SELECT COUNT(*) AS orders, SUM(amount) AS total
FROM lab_0403.tg117_0403.orders;
```

**Expected:** 5 orders, total 15,000.

3. Run **Cell 09 · Show the history after the restore**

```sql
DESCRIBE HISTORY lab_0403.tg117_0403.orders;
```

**Expected:** a new `RESTORE` row at the top. The `DELETE` is still listed: history is not rewritten.

### Step 4 — Read by time

**Work in** · Notebook · **Cell 10**

People usually remember a time, not a version number. You can ask for the table as it was at a moment.

1. Run **Cell 10**. It reads the table as of the moment the good version was saved.

**Cell 10 · Read the table by timestamp**

```python
good_time = history.where(f"version = {good_version}").selectExpr("CAST(timestamp AS STRING)").first()[0]
display(spark.sql(f"SELECT COUNT(*) AS orders FROM lab_0403.tg117_0403.orders TIMESTAMP AS OF '{good_time}'"))
```

**Expected:** 5.

> [!IMPORTANT]
> Time travel is not a backup. By default, old data files are kept for 7 days. On Databricks Runtime 18.0 and above, a query for a version older than that is blocked, even though the history still lists it.

<details>
<summary><b>Restart the lab</b></summary>

Run **Cell 01** again. The new table content gets a new version, so the history keeps growing. For a clean history, run this cell first.

**Cell 11 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS lab_0403.tg117_0403 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>Recover only some rows</b></summary>

`RESTORE` replaces the whole table, including correct changes made after the version you restore. If other writers have added good data since the mistake, insert only the lost rows from the old version:

```sql
INSERT INTO lab_0403.tg117_0403.orders
SELECT * FROM lab_0403.tg117_0403.orders VERSION AS OF 1
WHERE order_id NOT IN (SELECT order_id FROM lab_0403.tg117_0403.orders);
```

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. Why read an old version before restoring it?
2. Does `RESTORE` delete the history of the mistake?
3. What limits how far back you can travel?

</details>

<details>
<summary><b>Is the log kept for the same time as the data files?</b></summary>

No. The history log is kept for 30 days by default and data files for 7 days.

</details>

## References

- [Table history and time travel](https://docs.databricks.com/aws/en/delta/history)
- [RESTORE](https://docs.databricks.com/aws/en/sql/language-manual/delta-restore)

---

[Course map](../../../README.md) · **Next** · [04.04 — Schema management](../04_schema_management/lesson.md)
