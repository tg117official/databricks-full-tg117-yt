# 03.01 — Unity Catalog architecture

**Free Edition**

## Two tables named orders

The sales team and the testing team both create a table called `orders`, and a report reads the wrong one: 2 test rows instead of 4 real ones. How do you name data so that each table is unambiguous and can be governed?

| Table the report should read | Rows | Table it read | Rows |
|---|---:|---|---:|
| Sales orders | 4 | Test orders | 2 |

## The big picture

**Unity Catalog** is the Databricks layer that organizes and secures data. Every table has a **three-level name**: `catalog.schema.table`.

```mermaid
flowchart TD
    M["Metastore"] --> C1["Catalog: tg117_dev"]
    M --> C2["Catalog: workspace"]
    C1 --> S1["Schema: sales"]
    C1 --> S2["Schema: testing"]
    S1 --> T1["Table: orders"]
    S2 --> T2["Table: orders"]
    S1 --> V1["Views"]
    S1 --> F1["Volumes: files"]
```

| Level | What it is | EcomSphere use |
|---|---|---|
| **Metastore** | The top container of metadata for a region | One, set up for you |
| **Catalog** | A group of schemas | An environment or business area |
| **Schema** | A group of tables, views, and volumes | A team or a layer such as Bronze |
| **Table**, **view**, **volume** | Rows, a saved query, or files. All three sit side by side in a schema | `orders`, a report view, a landing folder |

**Unity Catalog** holds the **metadata**: names, columns, permissions, and lineage. The data itself is in files in cloud storage.

A volume has a path form of the same three levels: `/Volumes/catalog/schema/volume/file`.

## What you need

- A Databricks Free Edition workspace, where you can create catalogs.
- A new notebook. For a cell marked SQL, switch the cell language to **SQL**.

---

## Exercise

### Step 1 — Approach 1: use whatever schema is current

**Work in** · Notebook · **Cells 01–02**

A short name such as `orders` points into your **current** catalog and schema. The sales load and the test load both use the short name.

1. Run **Cell 01**. It creates sales orders, then test orders, under the same short name.

**Cell 01 · Create the same short name twice**

```sql
CREATE SCHEMA IF NOT EXISTS workspace.tg117_0301;
USE SCHEMA tg117_0301;

CREATE OR REPLACE TABLE orders AS
SELECT * FROM VALUES ('O1', 1000), ('O2', 2000), ('O3', 3000), ('O4', 4000) AS t(order_id, amount);

CREATE OR REPLACE TABLE orders AS
SELECT * FROM VALUES ('TEST1', 1), ('TEST2', 2) AS t(order_id, amount);
```

2. Run **Cell 02**. It counts the table a report would read.

**Cell 02 · Count the short name**

```sql
SELECT COUNT(*) AS rows FROM orders;
```

**Expected:** 2. The test load replaced the sales data, with no warning.

### Step 2 — Approach 2: give each team its own place

**Work in** · Notebook · **Cells 03–05**

You create a catalog for development with one schema for each team, and always write full names.

1. Run **Cell 03**. It creates the catalog and schemas.

**Cell 03 · Create the catalog and schemas**

```sql
CREATE CATALOG IF NOT EXISTS tg117_dev;
CREATE SCHEMA IF NOT EXISTS tg117_dev.sales COMMENT 'Real sales data';
CREATE SCHEMA IF NOT EXISTS tg117_dev.testing COMMENT 'Throwaway test data';
```

2. Run **Cell 04**. It creates both tables under full names.

**Cell 04 · Create both orders tables**

```sql
CREATE OR REPLACE TABLE tg117_dev.sales.orders AS
SELECT * FROM VALUES ('O1', 1000), ('O2', 2000), ('O3', 3000), ('O4', 4000) AS t(order_id, amount);

CREATE OR REPLACE TABLE tg117_dev.testing.orders AS
SELECT * FROM VALUES ('TEST1', 1), ('TEST2', 2) AS t(order_id, amount);
```

3. Run **Cell 05**. It counts both.

**Cell 05 · Count both tables**

```sql
SELECT 'sales' AS schema_name, COUNT(*) AS rows FROM tg117_dev.sales.orders
UNION ALL
SELECT 'testing', COUNT(*) FROM tg117_dev.testing.orders;
```

**Expected:** `sales` 4 and `testing` 2. Each name now points to exactly one table.

### Step 3 — Find the objects

**Work in** · Catalog Explorer, then notebook for **Cell 06**

**Catalog Explorer** is the screen for browsing Unity Catalog.

1. In the left sidebar, click **Catalog**.
2. Open `tg117_dev`, then `sales`, then `orders`.
3. Open the **Columns** and **Sample data** tabs.

**Expected:** two columns, `order_id` and `amount`, and 4 rows.

4. Run **Cell 06** in the notebook. It lists schemas and tables with SQL.

**Cell 06 · List schemas and tables**

```sql
SELECT table_schema, table_name, table_type
FROM tg117_dev.information_schema.tables
WHERE table_schema IN ('sales', 'testing')
ORDER BY table_schema;
```

**Expected:** two rows. Every catalog has an `information_schema` with views that describe its objects.

<details>
<summary><b>Restart the lab</b></summary>

Run this cell, then start again at Step 1.

**Cell 07 · Drop the lab objects**

```sql
DROP CATALOG IF EXISTS tg117_dev CASCADE;
DROP SCHEMA IF EXISTS workspace.tg117_0301 CASCADE;
```

</details>

## Go deeper

<details>
<summary><b>Ways to lay out catalogs</b></summary>

| Layout | Example | Good for |
|---|---|---|
| By environment | `dev.sales.orders`, `prod.sales.orders` | The same code in each environment with a different catalog |
| By business area | `sales.silver.orders` | Separate ownership for each area |

Many teams combine both, such as `sales_prod`.

</details>

## Check your understanding

1. What are the three parts of a table name?
2. Why did the report read 2 rows in Step 1?
3. Where do you find a table's columns without writing SQL?

## FAQ

<details>
<summary><b>What is the hive_metastore catalog?</b></summary>

It is the older, workspace-level table catalog that some existing workspaces still show. New work goes into Unity Catalog.

</details>

## References

- [What is Unity Catalog?](https://docs.databricks.com/aws/en/data-governance/unity-catalog/)
- [Information schema](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-information-schema)
