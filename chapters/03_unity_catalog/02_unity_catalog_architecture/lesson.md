# 03.02 — Unity Catalog architecture

**Free Edition**

## What is Unity Catalog?

**Unity Catalog** is the part of Databricks that helps you organize data, control who can use it and trace where it came from. Together, these activities are part of **data governance**.

For a table, Unity Catalog helps you answer three questions.

- **Name** · Which table am I reading?
- **Permissions** · Am I allowed to read or change it?
- **Lineage** · Where did its data come from, and which reports use it?

## How do you read a three-part table name?

In Unity Catalog, the full name of a table follows the pattern **`catalog.schema.table`**. Read it from left to right, starting with the largest group.

![In lab_0302.sales.orders, lab_0302 is the catalog, sales is the schema and orders is the table.](assets/three-part-name.svg)

Read `lab_0302.sales.orders` as “the **orders** table in the **sales** schema of the **lab_0302** catalog.”

A **metastore** sits above the catalogs. It keeps information about the objects, such as their names, columns and permissions. The table’s data files live in cloud storage. The three-part name starts at the catalog, one level below the metastore.

## Can two tables have the same name?

Yes. Two tables can share the **short name** `orders` when they belong to different schemas. Look at the middle part of each full name.

```mermaid
flowchart TD
    M["Metastore"] --> C["Catalog · lab_0302"]
    C --> S["Schema · sales"]
    C --> T["Schema · testing"]
    S --> A["Table · orders<br/>4 rows"]
    T --> B["Table · orders<br/>2 rows"]
```

| Full name | Which rows does it contain? |
|---|---|
| `lab_0302.sales.orders` | Four sales rows, `O1` to `O4` |
| `lab_0302.testing.orders` | Two test rows, `TEST1` and `TEST2` |

The two names point to different tables because the schema names differ. Within a single schema, each table needs a unique name.

## What happens if you write only `orders`?

For a saved table, Databricks fills in missing parts from your session. The **current catalog** and **current schema** are the ones selected for that session.

| Name you write | What Databricks fills in |
|---|---|
| `orders` | Current catalog and current schema |
| `sales.orders` | Current catalog |
| `lab_0302.sales.orders` | Nothing. All three parts are explicit. |

If you use `CREATE OR REPLACE TABLE` twice with the **same full name**, the second statement replaces the first table. The lab compares that result with two tables in separate schemas.

## What you need

- A personal Databricks Free Edition workspace with permission to create catalogs, schemas and tables.
- A new **SQL** notebook. Use a fresh practice catalog because the lab replaces tables.

### Create `lab_0302` in Catalog Explorer

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_0302` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_0302`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

## Exercise

### Step 1 — Use the same table name twice

**Work in** · Notebook · **Cells 01–02**

`USE CATALOG lab_0302` selects the catalog for this session. `USE SCHEMA tg117_0302` selects the schema inside it. Both table writes now target `lab_0302.tg117_0302.orders`, even though the code says only `orders`.

The first table write saves four rows. The second writes two test rows. Will the final count be 4, 6 or 2?

1. Run **Cell 01 · Create the same short name twice**

```sql
USE CATALOG lab_0302;
CREATE SCHEMA IF NOT EXISTS lab_0302.tg117_0302;
USE SCHEMA tg117_0302;

CREATE OR REPLACE TABLE orders AS
SELECT * FROM VALUES ('O1', 1000), ('O2', 2000), ('O3', 3000), ('O4', 4000) AS t(order_id, amount);

CREATE OR REPLACE TABLE orders AS
SELECT * FROM VALUES ('TEST1', 1), ('TEST2', 2) AS t(order_id, amount);
```

2. Run **Cell 02 · Count the short name**

```sql
SELECT COUNT(*) AS rows FROM orders;
```

**Expected:** **2 rows**. Both writes targeted `lab_0302.tg117_0302.orders`. The second write used `CREATE OR REPLACE`, so only `TEST1` and `TEST2` remain.

### Step 2 — Give each table its own schema

**Work in** · Notebook · **Cells 03–05**

Use the same six rows again. This time the full names specify two different schemas, `sales` and `testing`, inside the `lab_0302` catalog.

1. Run **Cell 03 · Create the two schemas**

```sql
CREATE SCHEMA IF NOT EXISTS lab_0302.sales COMMENT 'Real sales data';
CREATE SCHEMA IF NOT EXISTS lab_0302.testing COMMENT 'Throwaway test data';
```

2. Run **Cell 04 · Create both orders tables**

```sql
CREATE OR REPLACE TABLE lab_0302.sales.orders AS
SELECT * FROM VALUES ('O1', 1000), ('O2', 2000), ('O3', 3000), ('O4', 4000) AS t(order_id, amount);

CREATE OR REPLACE TABLE lab_0302.testing.orders AS
SELECT * FROM VALUES ('TEST1', 1), ('TEST2', 2) AS t(order_id, amount);
```

3. Run **Cell 05 · Count both tables**

```sql
SELECT 'sales' AS schema_name, COUNT(*) AS rows FROM lab_0302.sales.orders
UNION ALL
SELECT 'testing', COUNT(*) FROM lab_0302.testing.orders;
```

**Expected:** `sales` has **4 rows** and `testing` has **2 rows**. Both tables still exist. The different schema names keep the two sets of rows separate.

### Step 3 — Follow the three-part name in Catalog Explorer

**Work in** · Catalog Explorer, then notebook for **Cell 06**

**Catalog Explorer** is the screen for browsing Unity Catalog.

1. In the left sidebar, click **Catalog**.
2. Open `lab_0302`, then `sales`, then `orders`.
3. Check the column names on the table page, then open **Sample Data**.

**Expected:** two columns, `order_id` and `amount`, and 4 rows.

4. Under `lab_0302`, open `testing` → `orders` → **Sample Data**. Look for the two test rows.
5. In the notebook, run **Cell 06 · List schemas and tables**

```sql
SELECT table_schema, table_name, table_type
FROM lab_0302.information_schema.tables
WHERE table_schema IN ('sales', 'testing')
ORDER BY table_schema;
```

**Expected:** two rows in a fresh practice catalog. Both show `orders` in the `table_name` column. The `table_schema` column shows `sales` for one and `testing` for the other. The `information_schema` views describe the objects in the catalog.

<details>
<summary><b>Restart the lab</b></summary>

Remove just the three practice tables. Run Step 1 again to repeat the lab.

**Cell 07 · Drop the lab tables**

```sql
DROP TABLE IF EXISTS lab_0302.tg117_0302.orders;
DROP TABLE IF EXISTS lab_0302.sales.orders;
DROP TABLE IF EXISTS lab_0302.testing.orders;
```

</details>

## Go deeper

<details>
<summary><b>How does a file path differ from a table name?</b></summary>

A **volume** is a governed place for files inside a schema. Its name also has three parts, `catalog.schema.volume`. A file inside it has a path such as `/Volumes/catalog/schema/volume/file.csv`.

</details>

<details>
<summary><b>Ways to lay out catalogs</b></summary>

| Layout | Example | Good for |
|---|---|---|
| By environment | `dev.sales.orders`, `prod.sales.orders` | The same code in each environment with a different catalog |
| By business area | `sales.shared.orders` | Separate ownership for each area |

Many teams combine both, such as `sales_prod`.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. What are the three parts of a table name?
2. Why did the count in Step 1 return 2 instead of 6?
3. Where do you find a table's columns without writing SQL?

</details>

<details>
<summary><b>What is the hive_metastore catalog?</b></summary>

It is the older, workspace-level table catalog that some existing workspaces still show. New work goes into Unity Catalog.

</details>

## References

- [Create a catalog](https://learn.microsoft.com/en-us/azure/databricks/catalogs/create-catalog)
- [What is Unity Catalog?](https://docs.databricks.com/aws/en/data-governance/unity-catalog/)
- [Catalogs](https://docs.databricks.com/aws/en/catalogs/) · [Schemas](https://docs.databricks.com/aws/en/schemas/) · [USE SCHEMA](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-use-schema)
- [Catalog Explorer](https://docs.databricks.com/aws/en/catalog-explorer/)
- [Information schema](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-information-schema)

---

[Course map](../../../README.md) · **Next** · [03.03 — Data objects and storage](../03_data_objects_and_storage/lesson.md)
