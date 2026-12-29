# 07.03 — Change Data Feed

**Free Edition**

## Which of the rows changed?

A Silver table changes by 1 update, 1 delete, and 1 insert. The Gold job only sees the new table, so it rebuilds everything, and it cannot tell that a row was removed. How do you read just the changes of a Delta table?

| Silver orders | Rows |
|---|---:|
| Rows in the table | 3 |
| Rows that changed | 3, including one that is gone |

## The big picture

**Change Data Feed (CDF)** records the row-level changes of a Delta table, version by version. A **consumer** reads them after the last version it processed.

```mermaid
flowchart LR
    S["Silver table with CDF"] -->|"changes since version N"| C["Consumer"] --> G["Gold or another system"]
```

| `_change_type` | Meaning |
|---|---|
| `insert` | A new row |
| `update_preimage` | The row before an update |
| `update_postimage` | The row after an update |
| `delete` | A removed row |

CDC describes changes coming **from a source**. CDF is changes coming **out of a Delta table**.

| | Shows |
|---|---|
| Table history | Which operations ran on the table |
| Change Data Feed | Which rows each operation changed |

The feed records changes only from the version where you turn it on.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

---

## Exercise

### Step 1 — Turn on the feed and change the table

**Work in** · Notebook · **Cells 01–03**

The table starts with 3 orders. The feed records changes only from the moment it is enabled, so you enable it when you create the table.

1. Run **Cell 01**. It creates the table with the feed on.

**Cell 01 · Create orders with Change Data Feed**

```sql
CREATE SCHEMA IF NOT EXISTS workspace.tg117_0703;

CREATE OR REPLACE TABLE workspace.tg117_0703.orders (order_id STRING, amount INT)
TBLPROPERTIES (delta.enableChangeDataFeed = true);

INSERT INTO workspace.tg117_0703.orders VALUES ('O1', 1000), ('O2', 2000), ('O3', 3000);
```

2. Run **Cell 02**. It makes one change of each kind.

**Cell 02 · Update, delete, and insert**

```sql
UPDATE workspace.tg117_0703.orders SET amount = 1100 WHERE order_id = 'O1';
DELETE FROM workspace.tg117_0703.orders WHERE order_id = 'O2';
INSERT INTO workspace.tg117_0703.orders VALUES ('O4', 4000);
```

3. Run **Cell 03**. It shows the version of each change.

**Cell 03 · Show the versions**

```sql
DESCRIBE HISTORY workspace.tg117_0703.orders;
```

**Expected:** the creation, the first insert, the update, the delete, and the last insert. The first insert is version 1. Databricks may add `OPTIMIZE` versions of its own between the others, so your later numbers can have gaps.

### Step 2 — Read the changes

**Work in** · Notebook · **Cells 04–05**

A consumer has already processed the first insert, version 1. It now needs everything from version 2. Predict how many change rows it gets.

1. Run **Cell 04**. It reads the feed from version 2.

**Cell 04 · Read the changes from version 2**

```sql
SELECT order_id, amount, _change_type, _commit_version
FROM table_changes('workspace.tg117_0703.orders', 2)
ORDER BY _commit_version, _change_type;
```

**Expected:**

| order_id | amount | _change_type |
|---|---:|---|
| `O1` | 1100 | `update_postimage` |
| `O1` | 1000 | `update_preimage` |
| `O2` | 2000 | `delete` |
| `O4` | 4000 | `insert` |

`_commit_version` shows which change each row came from, in the order update, delete, insert.

2. Run **Cell 05**. It works out how much the total changed, from the feed alone.

**Cell 05 · Total change in amount**

```sql
SELECT SUM(CASE WHEN _change_type IN ('insert', 'update_postimage') THEN amount ELSE -amount END) AS change
FROM table_changes('workspace.tg117_0703.orders', 2);
```

**Expected:** 2100. The old total was 6000 and the new total is 8100.

<details>
<summary><b>Optional: process changes with a stream (Chapter 08 explains streaming)</b></summary>

### Step 3 — Process changes once with a stream

**Work in** · Notebook · **Cells 06–08**

Remembering version numbers by hand is error-prone. A **streaming read** keeps that position in a **checkpoint**, a folder it manages. The `availableNow` trigger processes what is waiting and then stops.

1. Run **Cell 06**. It creates the checkpoint folder's volume and defines the load.

**Cell 06 · Define a change consumer**

```python
spark.sql("CREATE VOLUME IF NOT EXISTS workspace.tg117_0703.files")

def read_changes():
    (spark.readStream
        .option("readChangeFeed", "true")
        .option("startingVersion", 0)
        .table("workspace.tg117_0703.orders")
        .writeStream
        .option("checkpointLocation", "/Volumes/workspace/tg117_0703/files/checkpoint")
        .trigger(availableNow=True)
        .toTable("workspace.tg117_0703.order_changes")
        .awaitTermination())
    print(spark.table("workspace.tg117_0703.order_changes").count())
```

2. Run **Cell 07**.

**Cell 07 · Consume the changes**

```python
read_changes()
```

**Expected:** 7, which is the 3 first inserts and the 4 rows in the table above.

3. Run **Cell 08**. It runs the consumer again.

**Cell 08 · Consume again**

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
spark.sql("DROP SCHEMA IF EXISTS workspace.tg117_0703 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>How long the changes are kept</b></summary>

Change data follows the table's retention. `VACUUM` can remove it, so a consumer that is stopped for longer than the retention period can't catch up from the feed and needs a full reload. Don't treat the feed as a permanent audit log; copy it to a table if you need one.

</details>

## Check your understanding

1. Why does an update give two rows?
2. Which change can't be seen by comparing only current rows with a watermark?
3. What does the checkpoint remember?

## FAQ

<details>
<summary><b>Can I turn on the feed for an existing table?</b></summary>

Yes, with `ALTER TABLE ... SET TBLPROPERTIES (delta.enableChangeDataFeed = true)`. Changes made before that are not recorded.

</details>

## References

- [Change data feed](https://docs.databricks.com/aws/en/delta/delta-change-data-feed)
- [table_changes](https://docs.databricks.com/aws/en/sql/language-manual/functions/table_changes)
