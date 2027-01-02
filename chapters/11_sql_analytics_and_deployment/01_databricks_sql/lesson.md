# 11.01 — Databricks SQL

**Free Edition**

## Do you need an average or the latest value?

A device sends three temperature readings. An **average** answers “What was typical?” The **latest row** answers “What did the device report last?” They can give different results.

```mermaid
flowchart TD
    A["SQL Editor · write SQL"] --> B["SQL warehouse · execute it"]
    B --> V["View · six readings"]
    V --> G["GROUP BY · one average per device"]
    V --> R["ROW_NUMBER · rank each device's readings"]
```

**Databricks SQL** provides an editor for writing and saving queries. A **SQL warehouse** supplies the compute. A **view** saves a query under a name so you can reuse it.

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

### Step 1 — Save six readings as a view

**Work in** · SQL Editor → new query → select the SQL warehouse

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

| Device | Average | Latest sample | Latest temperature |
|---|---:|---:|---:|
| A | 20°C | 3 | 23°C |
| B | 22°C | 3 | 20°C |

**Expected** · The query returns the device, sample number and latest temperature. A is now warmer. Using `MAX(temp_c)` would return 24 for B, its first reading.

Include a unique tie-breaker in the window order if two readings can have the same timestamp.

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

- [Databricks SQL](https://docs.databricks.com/aws/en/sql/)
- [SQL warehouses](https://docs.databricks.com/aws/en/compute/sql-warehouse/)
- [Views](https://docs.databricks.com/aws/en/views/)

---

[Course map](../../../README.md) · **Next** · [11.02 — AI/BI dashboards](../02_ai_bi_dashboards/lesson.md)
