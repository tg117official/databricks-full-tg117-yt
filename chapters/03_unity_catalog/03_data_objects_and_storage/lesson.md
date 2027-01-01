# 03.03 — Data objects and storage

**Free Edition**

## When should you use a table, a view or a volume?

A CSV file and a table created from it are separate objects. Load three rows from the file and insert `O4` into the table. Which object has four rows now?

**Unity Catalog** gives you two choices. First, decide whether you need rows or files. Then decide who manages their storage.

| Data you need | Managed by Unity Catalog | External storage you control |
|---|---|---|
| Structured rows, queried by name | **Managed table** (Delta by default) | **External table** |
| Files, read by path | **Managed volume** | **External volume** |

A **volume** can hold CSV, JSON, Parquet, images or documents. Use `/Volumes/catalog/schema/volume/file` to read a file.

A **view** stores a query. Dropping a view removes the query. Dropping an external object leaves the files in your storage. Unity Catalog manages cleanup for managed objects.

## Three objects, three different roles

```mermaid
flowchart TD
    F["landing / orders.csv · 3 rows"] -->|Load| T["orders · 3 rows"]
    T -->|Insert O4| U["orders · 4 rows"]
    U -->|Filter Pune| V["pune_orders · 3 rows"]
```

The view reads the table each time. The file keeps its original three rows.

## What you need

- A Databricks Free Edition workspace for the managed objects. The external storage example uses a paid workspace such as Azure Databricks and is for reference.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

## Exercise

### Step 1 — Put a file in a managed volume

**Work in** · Notebook · **Cells 01–02**, then Catalog Explorer

Files such as CSV can't be queried by a table name until you load them. A volume gives them a governed home.

1. Run **Cell 01**. It creates the schema and volume, and writes a CSV file with 3 orders.

**Cell 01 · Create a volume and a file**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.tg117_0302")
spark.sql("CREATE VOLUME IF NOT EXISTS workspace.tg117_0302.landing")

path = "/Volumes/workspace/tg117_0302/landing/orders.csv"
dbutils.fs.put(path, "order_id,city,amount\nO1,Pune,1500\nO2,Delhi,500\nO3,Pune,9000\n", True)
```

2. Run **Cell 02 · Read the file**

```python
display(spark.read.option("header", True).csv(path))
```

**Expected:** 3 rows.

3. In the left sidebar, click **Catalog**, and open `workspace`, `tg117_0302`, **Volumes**, `landing`.

**Expected:** the file `orders.csv`. On this screen you can also upload files with **Upload to this volume**.

### Step 2 — Create a table and a view

**Work in** · Notebook · **Cells 03–05**

The table is a copy of the file's rows, stored by Unity Catalog. The view shows only Pune orders and stores nothing. Predict: what happens to the view when a Pune order is added to the table?

1. Run **Cell 03 · Create a table and a view**

```sql
CREATE OR REPLACE TABLE workspace.tg117_0302.orders AS
SELECT order_id, city, CAST(amount AS INT) AS amount
FROM read_files('/Volumes/workspace/tg117_0302/landing/orders.csv', format => 'csv', header => true);

CREATE OR REPLACE VIEW workspace.tg117_0302.pune_orders AS
SELECT * FROM workspace.tg117_0302.orders WHERE city = 'Pune';
```

2. Run **Cell 04 · Add an order and read the view**

```sql
INSERT INTO workspace.tg117_0302.orders VALUES ('O4', 'Pune', 700);

SELECT COUNT(*) AS rows, SUM(amount) AS total FROM workspace.tg117_0302.pune_orders;
```

**Expected:** 3 rows, total 11200. The view ran its query again, so it sees the new order.

3. Run **Cell 05 · Describe the table**

```sql
DESCRIBE TABLE EXTENDED workspace.tg117_0302.orders;
```

**Expected:** a `Type` row with `MANAGED`.

### Step 3 — Drop the table and see what remains

**Work in** · Notebook · **Cells 06–08**

Predict which object still works after the drop. **The view query in Cell 07 is meant to fail.**

1. Run **Cell 06 · Drop the managed table**

```sql
DROP TABLE workspace.tg117_0302.orders;
```

2. Run **Cell 07 · Read the view**

```sql
SELECT * FROM workspace.tg117_0302.pune_orders;
```

**Expected:** an error that the view depends on something that does not exist (`UC_DEPENDENCY_DOES_NOT_EXIST`). The view still exists, but its source does not.

3. Run **Cell 08 · Read the file again**

```python
print(spark.read.option("header", True).csv(path).count())
```

**Expected:** 3. Only the table received `O4`.

![After dropping orders, the CSV still holds O1 to O3. The Pune view still exists but has lost its source.](assets/drop-result.svg)

> [!TIP]
> `DROP TABLE` doesn't delete a managed table's files at once. By default you can recover the table for 7 days with `UNDROP TABLE workspace.tg117_0302.orders;`.

<details>
<summary><b>Restart the lab</b></summary>

Run this cell, then start again at Step 1.

**Cell 09 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS workspace.tg117_0302 CASCADE")
```

</details>

## How external storage works

In a paid workspace, an admin connects a cloud path to a **storage credential**, the identity used to reach the files. The path and credential together form an **external location** with its own permissions.

```mermaid
flowchart TD
    C["Storage credential"] --> L["External location"]
    P["Cloud path"] --> L
    L --> T["External table"]
    L --> V["External volume"]
```

<details>
<summary><b>Azure example with your own storage</b></summary>

```text
CREATE TABLE sales.raw.orders (order_id STRING, amount INT)
LOCATION 'abfss://<container>@<storage-account>.dfs.core.windows.net/orders';

CREATE EXTERNAL VOLUME sales.raw.landing
LOCATION 'abfss://<container>@<storage-account>.dfs.core.windows.net/landing';
```

Use managed objects by default. Use external ones when other tools must reach the same files, or the data already lives in storage that you control.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. What does a view store?
2. After `DROP TABLE` on an external table, what happens to the files?
3. When would you use a volume instead of a table?

</details>

<details>
<summary><b>What is a materialized view?</b></summary>

It stores the result of its query and refreshes it, unlike a normal view.

</details>

## References

- [Managed tables](https://docs.databricks.com/aws/en/tables/managed)
- [Volumes](https://docs.databricks.com/aws/en/volumes/)
- [External locations](https://docs.databricks.com/aws/en/connect/unity-catalog/cloud-storage/external-locations)
- [read_files](https://docs.databricks.com/aws/en/sql/language-manual/functions/read_files)

---

[Course map](../../../README.md) · **Next** · [03.04 — Governance and lineage](../04_governance_and_lineage/lesson.md)
