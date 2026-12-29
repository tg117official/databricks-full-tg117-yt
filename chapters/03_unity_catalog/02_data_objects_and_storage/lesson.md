# 03.02 — Data objects and storage

**Free Edition**

## The table was dropped. Where did the file go?

An engineer drops an `orders` table and expects to reload it from the original CSV. Whether the CSV still exists depends on where it was kept and who manages it. Which objects hold your data, and what does `DROP` remove?

| Object dropped | Data removed |
|---|---|
| Managed table | The table, and later its files. You can undo the drop for a limited time |
| External table | The table only; files stay |
| View | The saved query only; no data |

## The big picture

A **table** holds rows. A **view** holds a query. A **volume** holds files.

A volume is for files that aren't tables yet, or never will be: CSV, JSON, Parquet, documents, and images. You reach a file by its path, `/Volumes/catalog/schema/volume/file`, and Unity Catalog controls who can read or write it.

**Managed** means Unity Catalog chooses the storage location and removes the data when you drop the object. **External** means you choose the location, and dropping the object leaves the files.

```mermaid
flowchart LR
    F["CSV in a volume"] -->|"load"| T["Table"] -->|"saved query"| V["View"]
```

| Object | Holds | Read it with |
|---|---|---|
| Managed table | Rows, Delta by default | Table name |
| External table | Rows in your cloud path | Table name |
| View | A query | View name |
| Managed volume | Files | A `/Volumes/...` path |
| External volume | Files in your cloud path | A `/Volumes/...` path |

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

---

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

2. Run **Cell 02**. It reads the file by its path.

**Cell 02 · Read the file**

```python
display(spark.read.option("header", True).csv(path))
```

**Expected:** 3 rows.

3. In the left sidebar, click **Catalog**, and open `workspace`, `tg117_0302`, **Volumes**, `landing`.

**Expected:** the file `orders.csv`. On this screen you can also upload files with **Upload to this volume**.

### Step 2 — Create a table and a view

**Work in** · Notebook · **Cells 03–05**

The table is a copy of the file's rows, stored by Unity Catalog. The view shows only Pune orders and stores nothing. Predict: what happens to the view when a Pune order is added to the table?

1. Run **Cell 03**. It creates the managed table and the view.

**Cell 03 · Create a table and a view**

```sql
CREATE OR REPLACE TABLE workspace.tg117_0302.orders AS
SELECT order_id, city, CAST(amount AS INT) AS amount
FROM read_files('/Volumes/workspace/tg117_0302/landing/orders.csv', format => 'csv', header => true);

CREATE OR REPLACE VIEW workspace.tg117_0302.pune_orders AS
SELECT * FROM workspace.tg117_0302.orders WHERE city = 'Pune';
```

2. Run **Cell 04**. It adds a Pune order to the table and reads the view.

**Cell 04 · Add an order and read the view**

```sql
INSERT INTO workspace.tg117_0302.orders VALUES ('O4', 'Pune', 700);

SELECT COUNT(*) AS rows, SUM(amount) AS total FROM workspace.tg117_0302.pune_orders;
```

**Expected:** 3 rows, total 11200. The view ran its query again, so it sees the new order.

3. Run **Cell 05**. It shows what kind of object the table is.

**Cell 05 · Describe the table**

```sql
DESCRIBE TABLE EXTENDED workspace.tg117_0302.orders;
```

**Expected:** a `Type` row with `MANAGED`.

### Step 3 — Drop the table and see what remains

**Work in** · Notebook · **Cells 06–08**

Predict which of the view and the CSV file still work after the table is dropped.

1. Run **Cell 06**. It drops the table.

**Cell 06 · Drop the managed table**

```sql
DROP TABLE workspace.tg117_0302.orders;
```

2. Run **Cell 07**. It reads the view.

**Cell 07 · Read the view**

```sql
SELECT * FROM workspace.tg117_0302.pune_orders;
```

**Expected:** an error that the view depends on something that does not exist (`UC_DEPENDENCY_DOES_NOT_EXIST`). The view still exists, but its source does not.

3. Run **Cell 08**. It reads the file.

**Cell 08 · Read the file again**

```python
print(spark.read.option("header", True).csv(path).count())
```

**Expected:** 3. The file is in the volume, not in the table. The row `O4` was only in the table.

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

## Go deeper

<details>
<summary><b>External tables and volumes (needs your own cloud storage)</b></summary>

Free Edition has no custom storage, so this part is for a paid workspace such as Azure Databricks. An admin sets up two objects once:

1. A **storage credential**: the identity Databricks uses to reach your storage.
2. An **external location**: a storage path joined with that credential, with its own permissions.

```mermaid
flowchart LR
    SC["Storage credential"] --> EL["External location: a path"]
    EL --> ET["External table"]
    EL --> EV["External volume"]
```

```text
CREATE TABLE sales.raw.orders (order_id STRING, amount INT)
LOCATION 'abfss://<container>@<storage-account>.dfs.core.windows.net/orders';

CREATE EXTERNAL VOLUME sales.raw.landing
LOCATION 'abfss://<container>@<storage-account>.dfs.core.windows.net/landing';
```

Use managed objects by default. Use external ones when other tools must reach the same files, or the data already lives in storage that you control.

</details>

## Check your understanding

1. What does a view store?
2. After `DROP TABLE` on an external table, what happens to the files?
3. When would you use a volume instead of a table?

## FAQ

<details>
<summary><b>What is a materialized view?</b></summary>

It stores the result of its query and refreshes it, unlike a normal view. Chapter 09 builds one.

</details>

## References

- [Managed tables](https://docs.databricks.com/aws/en/tables/managed)
- [Volumes](https://docs.databricks.com/aws/en/volumes/)
- [External locations](https://docs.databricks.com/aws/en/connect/unity-catalog/cloud-storage/external-locations)
- [read_files](https://docs.databricks.com/aws/en/sql/language-manual/functions/read_files)
