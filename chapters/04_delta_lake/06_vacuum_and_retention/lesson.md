# 04.06 — VACUUM and retention

**Free Edition**

## What does VACUUM do?

Delete two of three orders from a Delta table and a query shows one. The old files can still be in storage, holding all three.

Delta keeps them so you can read earlier versions. **`VACUUM`** is the command that removes files the table no longer uses, once they’re old enough.

| After deleting 2 of 3 orders | Count |
|---|---:|
| Rows a query returns | 1 |
| Rows still stored in old files | 3 |

| Term | Meaning |
|---|---|
| Active file | A file the current version needs |
| Obsolete file | A file the current version no longer needs, though older versions may |
| Retention period | The least time an obsolete file is kept |

## When is a file removed?

```mermaid
flowchart TD
    A["Version 0 · 3 orders"] -->|Delete 2| B["Current read · 1 order"]
    A --> C["Old files still needed by V0"]
    C --> D["Within retention · keep"]
    D --> E["Past retention and unused"]
    E -->|VACUUM| F["Permanently removed"]
```

The retention clock starts when a file becomes obsolete. Active files stay, however old they are.

The history can still list a version whose files are gone. To read an old version you need its log entries, its data files and a time within the allowed range.

| Table property | Default | Controls |
|---|---|---|
| `delta.deletedFileRetentionDuration` | 7 days | How long obsolete data files are kept |
| `delta.logRetentionDuration` | 30 days | How long history entries are kept |

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

Create `lab_0406` in Catalog Explorer before running the first cell. Reserve `tg117_0406` inside it for this exercise.

<details>
<summary><b>Create the lab_0406 catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_0406` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_0406`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

## Exercise

### Step 1 — Create obsolete data

**Work in** · Notebook · **Cells 01–03**

You create 3 orders and delete 2 of them.

1. Run **Cell 01 · Create and delete orders**

```sql
CREATE SCHEMA IF NOT EXISTS lab_0406.tg117_0406;

CREATE OR REPLACE TABLE lab_0406.tg117_0406.orders AS
SELECT * FROM VALUES ('O1', 1000), ('O2', 2000), ('O3', 3000) AS t(order_id, amount);

DELETE FROM lab_0406.tg117_0406.orders WHERE order_id IN ('O1', 'O2');
```

2. Run **Cell 02 · Compare the two versions**

```sql
SELECT 'current' AS version, COUNT(*) AS rows FROM lab_0406.tg117_0406.orders
UNION ALL
SELECT 'version 0', COUNT(*) FROM lab_0406.tg117_0406.orders VERSION AS OF 0;
```

**Expected:** 1 row now, 3 rows in version 0. The old data is still stored.

3. Run **Cell 03 · Show the history**

```sql
DESCRIBE HISTORY lab_0406.tg117_0406.orders;
```

**Expected:** the table creation and a `DELETE`.

### Step 2 — Preview with a dry run

**Work in** · Notebook · **Cell 04**

A **dry run** shows what `VACUUM` would remove without removing anything. The delete happened a minute ago. How many files will it list?

1. Run **Cell 04**. It previews the cleanup.

**Cell 04 · Preview the cleanup**

```sql
VACUUM lab_0406.tg117_0406.orders DRY RUN;
```

**Expected:** no files listed. The obsolete data is only minutes old, and the retention period is 7 days.

> [!CAUTION]
> Files removed by `VACUUM` can't be recovered. Run a dry run first, and keep the retention at least as long as your longest job and your recovery need.

<details>
<summary><b>Optional: see what a short retention costs</b></summary>

> [!CAUTION]
> This optional test permanently removes files from the isolated lab table. The final read of version 0 is meant to fail. Stop after the dry run if you need the old data.

### Step 3 — See what a short retention costs

**Work in** · Notebook · **Cells 05–07**

To see the effect without waiting a week, you set the retention of this lab table to 0 hours. Never do this on a real table: a running job or reader can lose files that it needs.

1. Run **Cell 05 · Shorten retention and preview**

```sql
ALTER TABLE lab_0406.tg117_0406.orders
SET TBLPROPERTIES ('delta.deletedFileRetentionDuration' = '0 hours');

VACUUM lab_0406.tg117_0406.orders DRY RUN;
```

**Expected:** one or more rows, one for each file that would be removed. On serverless compute the `path` column can appear blank.

2. Run **Cell 06 · Vacuum the lab table**

```sql
VACUUM lab_0406.tg117_0406.orders;
```

3. Run **Cell 07 · Try to read the old version**

```sql
SELECT SUM(amount) AS total FROM lab_0406.tg117_0406.orders VERSION AS OF 0;
```

**Expected:** an error that you can't time travel beyond `delta.deletedFileRetentionDuration`. Version 0 is still in the history, but it can't be read: it is older than the retention period, and `VACUUM` removed its files. The current version still returns 1 row.

> [!NOTE]
> The query adds up `amount` so that it has to open the data files. A plain `COUNT(*)` can sometimes be answered from the log alone.

**Check your result.**

| | 7-day retention | 0 hours and `VACUUM` |
|---|---|---|
| Current rows | 1 | 1 |
| Read version 0 data | Total 6000 | Error |

</details>

<details>
<summary><b>Restart the lab</b></summary>

Run this cell, then start again at Step 1.

**Cell 08 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS lab_0406.tg117_0406 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>You may not need to run VACUUM yourself</b></summary>

**Predictive optimization** runs `VACUUM`, `OPTIMIZE`, and statistics collection on Unity Catalog managed tables for you. It is enabled by default on supported accounts, and account admins can turn it off.

`VACUUM ... LITE` uses the transaction log to find files to remove, which is faster than listing the whole folder.

</details>

<details>
<summary><b>Removing personal data</b></summary>

`DELETE` alone does not erase a customer's data, because old files still hold it. It is gone only after `VACUUM` removes those files. Tables with deletion vectors may also need `REORG TABLE ... APPLY (PURGE)` before the vacuum.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. Why did the first dry run list nothing?
2. What do you lose when `VACUUM` removes a file?
3. Which setting controls how long obsolete data files are kept?

</details>

<details>
<summary><b>Does VACUUM delete the table history?</b></summary>

No. It removes data files. History entries are removed on their own schedule, after 30 days by default.

</details>

## References

- [VACUUM](https://docs.databricks.com/aws/en/delta/vacuum)
- [Time travel retention](https://docs.databricks.com/aws/en/delta/history)
- [Predictive optimization](https://docs.databricks.com/aws/en/optimizations/predictive-optimization)

---

[Course map](../../../README.md) · **Next** · [05.01 — Data sources and ingestion](../../05_data_ingestion_and_transformation/01_data_sources_and_ingestion/lesson.md)
