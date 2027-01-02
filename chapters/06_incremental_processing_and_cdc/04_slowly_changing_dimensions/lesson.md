# 06.04 — Slowly Changing Dimensions

**Free Edition**

## What is a slowly changing dimension?

A customer buys something while living in Pune, then moves to Mumbai. Which city should a report show for that sale?

A **dimension** is a table that describes something, such as a customer or a product. Its details change now and then. A **slowly changing dimension (SCD)** is a rule for what to keep when they do.

| Type | What happens on a change | Use it to… |
|---|---|---|
| Type 0 | Keep the original value forever | Remember a first value |
| Type 1 | Overwrite the old value | Correct a typo |
| Type 2 | Close the old row and add a new one | Keep past reports accurate |

## Which city does the sale belong to?

Customer `C1` has a sale of 5,000 on 10 November and moves on 1 December.

| For customer `C1` | Type 1 | Type 2 |
|---|---|---|
| Rows after the move | Mumbai | Pune and Mumbai |
| City on a report for 10 November | Mumbai | **Pune** |

![Type 1 assigns all C1 sales to Mumbai. Type 2 assigns the 10 November sale to Pune and starts the Mumbai version on 1 December.](assets/customer-history.svg)

Type 2 needs to know when each row was true.

| Column | Meaning |
|---|---|
| `start_date` | The first day this version applies. It is included |
| `end_date` | The day it stops applying. It is not included |
| `is_current` | `true` for the one open row of each customer |

To find the right version, match the customer and check that the sale date falls in that range.

The **natural key**, `customer_id`, identifies the customer. A **surrogate key** is an extra ID that can identify one version. This lab uses dates instead.

> [!NOTE]
> This lesson builds Type 2 with two statements. If the second fails, a customer can be left without a current row. Run both again, or use AUTO CDC in a pipeline.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

Create `lab_0604` in Catalog Explorer before running the first cell. Reserve `tg117_0604` inside it for this exercise.

<details>
<summary><b>Create the lab_0604 catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_0604` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_0604`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

## Exercise

### Step 1 — Create the dimension and the sale

**Work in** · Notebook · **Cell 01**

`C1` lives in Pune and has a sale of 5,000 on 10 November. On 1 December `C1` moves to Mumbai, and `C2` is a new customer in Delhi.

1. Run **Cell 01 · Create the lab tables**

```sql
CREATE SCHEMA IF NOT EXISTS lab_0604.tg117_0604;

CREATE OR REPLACE TABLE lab_0604.tg117_0604.customer_type1 AS
SELECT 'C1' AS customer_id, 'Pune' AS city;

CREATE OR REPLACE TABLE lab_0604.tg117_0604.customer_type2 AS
SELECT 'C1' AS customer_id, 'Pune' AS city,
       DATE'2026-01-01' AS start_date, CAST(NULL AS DATE) AS end_date, true AS is_current;

CREATE OR REPLACE TABLE lab_0604.tg117_0604.sales AS
SELECT 'C1' AS customer_id, DATE'2026-11-10' AS sale_date, 5000 AS amount;

CREATE OR REPLACE TABLE lab_0604.tg117_0604.changes AS
SELECT * FROM VALUES
  ('C1', 'Mumbai', DATE'2026-12-01'),
  ('C2', 'Delhi',  DATE'2026-12-01')
AS t(customer_id, city, change_date);
```

### Step 2 — Type 1, overwrite

**Work in** · Notebook · **Cell 02**

1. Run **Cell 02 · Apply Type 1 and report**

```sql
MERGE INTO lab_0604.tg117_0604.customer_type1 t
USING lab_0604.tg117_0604.changes s ON t.customer_id = s.customer_id
WHEN MATCHED THEN UPDATE SET t.city = s.city
WHEN NOT MATCHED THEN INSERT (customer_id, city) VALUES (s.customer_id, s.city);

SELECT c.city, SUM(s.amount) AS revenue
FROM lab_0604.tg117_0604.sales s
JOIN lab_0604.tg117_0604.customer_type1 c ON s.customer_id = c.customer_id
GROUP BY c.city;
```

**Expected:** Mumbai 5000. The November sale moved with the customer.

Type 1 is right for corrections, such as a misspelled name.

### Step 3 — Type 2, keep versions

**Work in** · Notebook · **Cells 03–05**

Type 2 takes two actions. Close the current row of a customer who changed, then add the new version. How many rows will the table have?

1. Run **Cell 03 · Close the changed version**

```sql
MERGE INTO lab_0604.tg117_0604.customer_type2 t
USING lab_0604.tg117_0604.changes s
ON t.customer_id = s.customer_id AND t.is_current
WHEN MATCHED AND t.city <> s.city THEN
  UPDATE SET t.end_date = s.change_date, t.is_current = false;
```

**Expected:** 1 row updated.

2. Run **Cell 04 · Add the new versions**

```sql
INSERT INTO lab_0604.tg117_0604.customer_type2
SELECT s.customer_id, s.city, s.change_date, CAST(NULL AS DATE), true
FROM lab_0604.tg117_0604.changes s
LEFT ANTI JOIN lab_0604.tg117_0604.customer_type2 t
  ON s.customer_id = t.customer_id AND t.is_current;
```

**Expected:** 2 rows inserted.

3. Run **Cell 05 · Read the versions**

```sql
SELECT * FROM lab_0604.tg117_0604.customer_type2 ORDER BY customer_id, start_date;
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

1. Run **Cell 06 · Report with history**

```sql
SELECT c.city, SUM(s.amount) AS revenue
FROM lab_0604.tg117_0604.sales s
JOIN lab_0604.tg117_0604.customer_type2 c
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
spark.sql("DROP SCHEMA IF EXISTS lab_0604.tg117_0604 CASCADE")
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

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. Which type suits correcting a typo?
2. Why does the Type 2 join need dates?
3. What made the rerun of Cells 03 and 04 safe?

</details>

<details>
<summary><b>Is Type 2 the same as Delta time travel?</b></summary>

No. Time travel reads old table versions for a limited time. Type 2 keeps business history as ordinary rows for as long as you want it.

</details>

## References

- [Change data capture and SCD](https://docs.databricks.com/aws/en/ldp/cdc)
- [MERGE INTO](https://docs.databricks.com/aws/en/sql/language-manual/delta-merge-into)

---

[Course map](../../../README.md) · **Next** · [07.01 — Structured Streaming fundamentals](../../07_structured_streaming_and_auto_loader/01_structured_streaming/lesson.md)
