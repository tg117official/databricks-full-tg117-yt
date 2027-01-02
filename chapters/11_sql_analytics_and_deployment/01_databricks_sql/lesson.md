# 11.01 — Databricks SQL

**Free Edition**

## Where does a SQL query run?

**Databricks SQL** lets you explore data, save queries and build reports. When you only need to answer a question with SQL, you can open the **SQL Editor**, choose a **SQL warehouse** and run the query.

The editor is where you write. The warehouse supplies the compute that reads the data and calculates the answer.

```mermaid
flowchart TD
    A["SQL Editor"] --> W["SQL warehouse"]
    B["AI/BI dashboard"] --> W
    C["External reporting tool"] --> W
    W -->|Reads with permission| D["Tables and views in Unity Catalog"]
    style W fill:#e2edfa,stroke:#37648a,color:#12344b
```

### Where should you work?

| If you want to… | Start with |
|---|---|
| Write SQL and explore a result | SQL Editor with a SQL warehouse |
| Use Python and SQL together | A notebook on serverless notebook compute |
| Keep a SQL analysis in notebook cells | A SQL notebook connected to a warehouse |
| Let others explore a chart | An AI/BI dashboard backed by a warehouse |

## Choosing a SQL warehouse

Free Edition gives you one **2X-Small** SQL warehouse. Use that one for this exercise. These are the three main types you may see in a paid workspace.

| Type | What it offers | When you might use it |
|---|---|---|
| Serverless | Databricks manages startup and adjusts resources as queries arrive | Interactive SQL and shared dashboards |
| Pro | Runs in your cloud account with additional control over networking | A data source needs a private network connection |
| Classic | Runs in your cloud account with basic SQL warehouse features | An existing setup with simple SQL needs |

**Size** affects how much compute a cluster has for a query. **Scaling** can add clusters when many people run queries at once. **Auto Stop** shuts down an idle warehouse after a set time.

## What can you save?

A **saved query** keeps your SQL in the workspace. Reopen it to edit or run it again. A **view** gives a query a name in Unity Catalog, so other queries can read it like a table.

```mermaid
flowchart TD
    A["Six temperature readings"] --> B["View · readings"]
    B --> C["Average per device<br/>Which was warmer overall?"]
    B --> D["Latest row per device<br/>Which is warmer now?"]
```

## What you need

Use a Free Edition workspace with access to its SQL warehouse.

Create `lab_1101` in Catalog Explorer before running the first cell. Reserve `tg117_1101` inside it for this exercise.

<details>
<summary><b>Create the lab_1101 catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_1101` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_1101`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

### Step 1 — Find the warehouse and create a view

1. In the sidebar, open **SQL Warehouses**. Find your warehouse and check its size and state.
2. Open **SQL Editor** and start a new query. Select that warehouse in the compute menu.
3. Find `lab_1101` in the catalog browser. You’ll create the schema and view below.

Run each cell separately. The warehouse may take a moment to start.

**Cell 01 · Create the practice schema**

```sql
CREATE SCHEMA IF NOT EXISTS lab_1101.tg117_1101;
```

**Cell 02 · Give the sample a name**

```sql
CREATE OR REPLACE VIEW lab_1101.tg117_1101.readings AS
SELECT * FROM VALUES
  ('A', 1, 18), ('A', 2, 19), ('A', 3, 23),
  ('B', 1, 24), ('B', 2, 22), ('B', 3, 20)
AS t(device, sample_no, temp_c);
```

**Expected** · In **Catalog**, refresh `lab_1101` → `tg117_1101`. The view `readings` has three columns. Higher sample numbers mean later readings.

### Step 2 — Group rows

**Work in** · SQL Editor

For device A, add 18, 19 and 23. Divide 60 by three to get **20°C**. A `GROUP BY` gives you one result per device.

**Cell 03 · Average by device**

```sql
SELECT device, COUNT(*) AS samples, AVG(temp_c) AS mean_c
FROM lab_1101.tg117_1101.readings
GROUP BY device
ORDER BY device;
```

**Expected** · A has three samples averaging 20°C. B has three averaging 22°C. B has the higher average.

### Step 3 — Keep the latest row per device

**Work in** · SQL Editor

A **window function** calculates a value for each row. `PARTITION BY` restarts the numbering at each device. Descending sample numbers put the newest row first.

| Device B, newest first | Temperature | Row number |
|---|---:|---:|
| Sample 3 | 20°C | 1 |
| Sample 2 | 22°C | 2 |
| Sample 1 | 24°C | 3 |

Keeping row 1 gives the latest reading.

**Cell 04 · Filter to rank one**

```sql
WITH ranked AS (
  SELECT device, sample_no, temp_c,
         ROW_NUMBER() OVER (
           PARTITION BY device ORDER BY sample_no DESC
         ) AS position_in_device
  FROM lab_1101.tg117_1101.readings
)
SELECT device, sample_no, temp_c
FROM ranked
WHERE position_in_device = 1
ORDER BY device;
```

**Compare the results from Cells 03 and 04**

| Device | Average | Latest sample | Latest temperature |
|---|---:|---:|---:|
| A | 20°C | 3 | 23°C |
| B | 22°C | 3 | 20°C |

**Expected** · The query returns the device, sample number and latest temperature. A is now warmer. Using `MAX(temp_c)` would return 24 for B, its first reading.

Include a unique tie-breaker in the window order if two readings can have the same timestamp.

### Step 4 — Find the same query later

1. Keep the `WITH ranked` query from Cell 04 in its own SQL Editor tab. Name it **Latest device readings** and save it in your workspace.
2. Run it. Open **Query History** in the sidebar and filter to your own recent runs.
3. Select the statement that reads `lab_1101.tg117_1101.readings`. Check its status, duration and warehouse.

The saved query is what you can edit. The history entry tells you about one execution. Run it again and look for a second entry.

<details>
<summary><b>Restart the lab</b></summary>

Run these statements separately after checking that the schema belongs to this exercise.

**Cell 05 · Remove the view**

```sql
DROP VIEW IF EXISTS lab_1101.tg117_1101.readings;
```

**Cell 06 · Remove the empty schema**

```sql
DROP SCHEMA IF EXISTS lab_1101.tg117_1101 RESTRICT;
```

</details>

## References

- [Warehouse types](https://docs.databricks.com/aws/en/compute/sql-warehouse/warehouse-types)
- [SQL Editor](https://docs.databricks.com/aws/en/sql/user/sql-editor/)
- [Query History](https://docs.databricks.com/aws/en/sql/user/queries/query-history)
- [Databricks SQL](https://docs.databricks.com/aws/en/sql/)
- [SQL warehouses](https://docs.databricks.com/aws/en/compute/sql-warehouse/)
- [Views](https://docs.databricks.com/aws/en/views/)

---

[Course map](../../../README.md) · **Next** · [11.02 — AI/BI dashboards](../02_ai_bi_dashboards/lesson.md)
