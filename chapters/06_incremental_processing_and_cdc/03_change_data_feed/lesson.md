# 06.03 — Change Data Feed

**Free Edition**

## What is Change Data Feed?

Suppose you copy a table of orders into a report every night. By the next night, some orders have changed. If you can find just those changes, you don’t have to copy the whole table again.

**Change Data Feed (CDF)** is a Delta Lake feature that records which rows changed in a table. You can read the inserts, updates and deletes made after you turn it on.

Counting rows isn’t enough to spot changes. A table can have three rows before and three rows after, even though one was updated, one deleted and one added.

| Term | What it tells you | Example |
|---|---|---|
| Table history | Which operations ran on the table | An `UPDATE` ran |
| Change Data Feed | Which rows those operations changed | `O1` went from 1,000 to 1,100 |
| Change Data Capture (CDC) | The wider practice of collecting changes, often from a source system | A shop database sends its changes to Databricks |

## What does the feed record?

Start with three orders, `O1`, `O2` and `O3`. Then update `O1`, delete `O2` and add `O4`.

```mermaid
flowchart TD
    A["O1 · update"] --> B["Before · 1,000"]
    A --> C["After · 1,100"]
    D["O2 · delete"] --> E["Remove 2,000"]
    F["O4 · insert"] --> G["Add 4,000"]
```

Each row in the feed has a column called `_change_type` that says what happened.

| Feed row | `_change_type` | Effect on total |
|---|---|---:|
| `O1` before the update | `update_preimage` | −1,000 |
| `O1` after the update | `update_postimage` | +1,100 |
| `O2` removed | `delete` | −2,000 |
| `O4` added | `insert` | +4,000 |

Read **preimage** as “the row before” and **postimage** as “the row after”.

That makes **four feed rows for three orders**, because an update gives two. The net change is **+2,100**. `O3` didn’t change, so it isn’t in the list.

## Where do you start reading next time?

Every change to a Delta table creates a numbered **version**. A **consumer** is the job or query that reads the changes. It notes the last version it finished and starts from the next one.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

Create `lab_0603` in Catalog Explorer before running the first cell. Reserve `tg117_0603` inside it for this exercise.

<details>
<summary><b>Create the lab_0603 catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_0603` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_0603`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

## Exercise

### Step 1 — Turn on the feed and change the table

**Work in** · Notebook · **Cells 01–03**

The table starts with 3 orders. The feed records changes only from the moment you turn it on, so you turn it on while creating the table.

1. Run **Cell 01 · Create orders with Change Data Feed**

```sql
CREATE SCHEMA IF NOT EXISTS lab_0603.tg117_0603;

CREATE OR REPLACE TABLE lab_0603.tg117_0603.orders (order_id STRING, amount INT)
TBLPROPERTIES (delta.enableChangeDataFeed = true);

INSERT INTO lab_0603.tg117_0603.orders VALUES ('O1', 1000), ('O2', 2000), ('O3', 3000);
```

The `TBLPROPERTIES` line is the switch that turns on the feed.

2. Run **Cell 02 · Update, delete, and insert**

```sql
UPDATE lab_0603.tg117_0603.orders SET amount = 1100 WHERE order_id = 'O1';
DELETE FROM lab_0603.tg117_0603.orders WHERE order_id = 'O2';
INSERT INTO lab_0603.tg117_0603.orders VALUES ('O4', 4000);
```

3. Run **Cell 03 · Show the versions**

```sql
DESCRIBE HISTORY lab_0603.tg117_0603.orders;
```

**Expected:** the creation, the first insert, the update, the delete, and the last insert. The first insert is version 1. Databricks may add `OPTIMIZE` versions of its own between the others, so your later numbers can have gaps.

### Step 2 — Read the changes

**Work in** · Notebook · **Cells 04–05**

Imagine your consumer has already processed the first insert, version 1. It now needs everything from version 2. How many change rows will it get?

1. Run **Cell 04 · Read the changes from version 2**

```sql
SELECT order_id, amount, _change_type, _commit_version
FROM table_changes('lab_0603.tg117_0603.orders', 2)
ORDER BY _commit_version, _change_type;
```

Read `table_changes(..., 2)` as “show the row changes from version 2 onwards.”

**Expected:**

| order_id | amount | _change_type |
|---|---:|---|
| `O1` | 1100 | `update_postimage` |
| `O1` | 1000 | `update_preimage` |
| `O2` | 2000 | `delete` |
| `O4` | 4000 | `insert` |

`_commit_version` shows which version each row came from, in the order update, delete, insert.

2. Run **Cell 05 · Total change in amount**

```sql
SELECT SUM(CASE WHEN _change_type IN ('insert', 'update_postimage') THEN amount ELSE -amount END) AS change
FROM table_changes('lab_0603.tg117_0603.orders', 2);
```

The query adds new values and subtracts old ones: 1,100 + 4,000 − 1,000 − 2,000.

**Expected:** 2100. The old total was 6000 and the new total is 8100.

<details>
<summary><b>Optional: process changes with a stream</b></summary>

### Step 3 — Process changes once with a stream

**Work in** · Notebook · **Cells 06–08**

Noting version numbers by hand is easy to get wrong. A **streaming read** can keep track for you. It saves its place in a **checkpoint**, a folder it manages. The `availableNow` trigger processes what is waiting and then stops.

1. Run **Cell 06 · Define a change consumer**

```python
spark.sql("CREATE VOLUME IF NOT EXISTS lab_0603.tg117_0603.files")

def read_changes():
    (spark.readStream
        .option("readChangeFeed", "true")
        .option("startingVersion", 0)
        .table("lab_0603.tg117_0603.orders")
        .writeStream
        .option("checkpointLocation", "/Volumes/lab_0603/tg117_0603/files/checkpoint")
        .trigger(availableNow=True)
        .toTable("lab_0603.tg117_0603.order_changes")
        .awaitTermination())
    print(spark.table("lab_0603.tg117_0603.order_changes").count())
```

2. Run **Cell 07 · Consume the changes**

```python
read_changes()
```

**Expected:** 7, which is the 3 first inserts and the 4 rows in the table above.

3. Run **Cell 08 · Consume again**

```python
read_changes()
```

**Expected:** 7. No change was read twice.

</details>

<details>
<summary><b>Restart the lab</b></summary>

Run this cell, then start again at Step 1. Dropping the schema also removes the checkpoint.

**Cell 09 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS lab_0603.tg117_0603 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>How long the changes are kept</b></summary>

Change data follows the table's retention. `VACUUM` can remove it, so a consumer that is stopped for longer than the retention period can't catch up from the feed and needs a full reload. Don't treat the feed as a permanent audit log; copy it to a table if you need one.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. Why does an update give two rows?
2. Which change can't be seen by comparing only current rows with a watermark?
3. What does the checkpoint remember?

</details>

<details>
<summary><b>Can I turn on the feed for an existing table?</b></summary>

Yes, with `ALTER TABLE ... SET TBLPROPERTIES (delta.enableChangeDataFeed = true)`. Changes made before that are not recorded.

</details>

## References

- [Change data feed](https://docs.databricks.com/aws/en/delta/delta-change-data-feed)
- [table_changes](https://docs.databricks.com/aws/en/sql/language-manual/functions/table_changes)

---

[Course map](../../../README.md) · **Next** · [06.04 — Slowly Changing Dimensions](../04_slowly_changing_dimensions/lesson.md)
