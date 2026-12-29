# 07.04 — Slowly Changing Dimensions

**Free Edition**

## Last year's sales moved to a new city

A customer who bought for 5,000 while living in Pune moves to Mumbai. After the customer table is updated, the report credits Mumbai with that sale. How do you keep the current value and the history?

| Report on the old sale | City shown |
|---|---|
| What happened | Pune |
| After overwriting the customer | Mumbai |

## The big picture

A **dimension** describes something, such as a customer. It changes slowly. An **SCD type** is a rule for handling a change.

| Type | Rule | History |
|---|---|---|
| **0** | Never change the value | The original only |
| **1** | Overwrite | None |
| **2** | Close the old row and add a new one | Full |

A Type 2 table has one row per **version**, with `start_date`, `end_date`, and `is_current`.

```mermaid
flowchart LR
    C["C1 moves"] --> O["Old row: Pune, end date set"]
    C --> N["New row: Mumbai, current"]
```

The **natural key**, such as `customer_id`, identifies the customer. A **surrogate key** identifies one version of that customer. The business decides the type: use Type 2 when old reports must keep the old value.

> [!NOTE]
> This lesson builds Type 2 with two statements. If the second fails, a customer can be left without a current row. Run both again, or use AUTO CDC (Chapter 09) in a pipeline.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

---

## Exercise

### Step 1 — Create the dimension and the sale

**Work in** · Notebook · **Cell 01**

`C1` lives in Pune and has a sale of 5,000 on 10 November. On 1 December `C1` moves to Mumbai, and `C2` is a new customer in Delhi.

1. Run **Cell 01**. It creates both dimension tables, the sale, and the changes.

**Cell 01 · Create the lab tables**

```sql
CREATE SCHEMA IF NOT EXISTS workspace.tg117_0704;

CREATE OR REPLACE TABLE workspace.tg117_0704.customer_type1 AS
SELECT 'C1' AS customer_id, 'Pune' AS city;

CREATE OR REPLACE TABLE workspace.tg117_0704.customer_type2 AS
SELECT 'C1' AS customer_id, 'Pune' AS city,
       DATE'2026-01-01' AS start_date, CAST(NULL AS DATE) AS end_date, true AS is_current;

CREATE OR REPLACE TABLE workspace.tg117_0704.sales AS
SELECT 'C1' AS customer_id, DATE'2026-11-10' AS sale_date, 5000 AS amount;

CREATE OR REPLACE TABLE workspace.tg117_0704.changes AS
SELECT * FROM VALUES
  ('C1', 'Mumbai', DATE'2026-12-01'),
  ('C2', 'Delhi',  DATE'2026-12-01')
AS t(customer_id, city, change_date);
```

### Step 2 — Approach 1: Type 1, overwrite

**Work in** · Notebook · **Cell 02**

1. Run **Cell 02**. It applies the changes and reports the sale by city.

**Cell 02 · Apply Type 1 and report**

```sql
MERGE INTO workspace.tg117_0704.customer_type1 t
USING workspace.tg117_0704.changes s ON t.customer_id = s.customer_id
WHEN MATCHED THEN UPDATE SET t.city = s.city
WHEN NOT MATCHED THEN INSERT (customer_id, city) VALUES (s.customer_id, s.city);

SELECT c.city, SUM(s.amount) AS revenue
FROM workspace.tg117_0704.sales s
JOIN workspace.tg117_0704.customer_type1 c ON s.customer_id = c.customer_id
GROUP BY c.city;
```

**Expected:** Mumbai 5000. The November sale moved with the customer.

Type 1 is right for corrections, such as a misspelled name.

### Step 3 — Approach 2: Type 2, keep versions

**Work in** · Notebook · **Cells 03–05**

Type 2 needs two actions: close the current row of a changed customer, then add the new version. Predict how many rows the table will have.

1. Run **Cell 03**. It closes the old row.

**Cell 03 · Close the changed version**

```sql
MERGE INTO workspace.tg117_0704.customer_type2 t
USING workspace.tg117_0704.changes s
ON t.customer_id = s.customer_id AND t.is_current
WHEN MATCHED AND t.city <> s.city THEN
  UPDATE SET t.end_date = s.change_date, t.is_current = false;
```

**Expected:** 1 row updated.

2. Run **Cell 04**. It inserts a version for each customer with no current row.

**Cell 04 · Add the new versions**

```sql
INSERT INTO workspace.tg117_0704.customer_type2
SELECT s.customer_id, s.city, s.change_date, CAST(NULL AS DATE), true
FROM workspace.tg117_0704.changes s
LEFT ANTI JOIN workspace.tg117_0704.customer_type2 t
  ON s.customer_id = t.customer_id AND t.is_current;
```

**Expected:** 2 rows inserted.

3. Run **Cell 05**. It reads the dimension.

**Cell 05 · Read the versions**

```sql
SELECT * FROM workspace.tg117_0704.customer_type2 ORDER BY customer_id, start_date;
```

**Expected:**

| customer_id | city | start_date | end_date | is_current |
|---|---|---|---|---|
| `C1` | Pune | 2026-01-01 | 2026-12-01 | false |
| `C1` | Mumbai | 2026-12-01 | | true |
| `C2` | Delhi | 2026-12-01 | | true |

4. Run **Cell 03** again, then **Cell 04** again.

**Expected:** 0 rows updated and 0 inserted. A rerun adds no version.

### Step 4 — Join each sale to the right version

**Work in** · Notebook · **Cell 06**

The sale of 10 November falls between 1 January and 1 December, so it belongs to the Pune row.

1. Run **Cell 06**. It joins on the key and the date range.

**Cell 06 · Report with history**

```sql
SELECT c.city, SUM(s.amount) AS revenue
FROM workspace.tg117_0704.sales s
JOIN workspace.tg117_0704.customer_type2 c
  ON s.customer_id = c.customer_id
 AND s.sale_date >= c.start_date
 AND (c.end_date IS NULL OR s.sale_date < c.end_date)
GROUP BY c.city;
```

**Expected:** Pune 5000.

The start date is included and the end date is not, so a sale on 1 December matches only the new row.

<details>
<summary><b>Restart the lab</b></summary>

Run **Cell 01** again. To remove everything, run this cell.

**Cell 07 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS workspace.tg117_0704 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>What production Type 2 also needs</b></summary>

- A **surrogate key**, a new number or hash for each version, so facts can point to one version.
- A comparison of every tracked column, safe for `NULL` values, with `<=>`.
- One change per customer in each batch, or processing in change order.

Lakeflow pipelines can build Type 1 and Type 2 tables for you with AUTO CDC.

</details>

## Check your understanding

1. Which type suits correcting a typo?
2. Why does the Type 2 join need dates?
3. What made the rerun of Cells 03 and 04 safe?

## FAQ

<details>
<summary><b>Is Type 2 the same as Delta time travel?</b></summary>

No. Time travel reads old table versions for a limited time. Type 2 keeps business history as ordinary rows for as long as you want it.

</details>

## References

- [Change data capture and SCD](https://docs.databricks.com/aws/en/ldp/cdc)
- [MERGE INTO](https://docs.databricks.com/aws/en/sql/language-manual/delta-merge-into)
