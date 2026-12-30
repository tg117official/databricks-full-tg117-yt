# 03.03 — Governance and lineage

**Free Edition**

## How can you share only selected columns?

A table contains three rows with email addresses. A **view** can show only city totals. With **Unity Catalog**, you can give someone permission to query that view while restricting access to the source table.

| City | Orders | Revenue visible to analysts |
|---|---:|---:|
| Delhi | 1 | 500 |
| Pune | 2 | 1,500 + 9,000 = **10,500** |

## Who can read the view?

A **principal** is a user, group or service principal that receives permissions. A **grant** gives that principal a privilege on an object. Reading this view requires all three permissions below.

```mermaid
flowchart TD
    G["Practice group · account users"] --> C["USE CATALOG · workspace"]
    C --> S["USE SCHEMA · tg117_0303"]
    S --> V["SELECT · city_sales"]
```

**Effective access** includes permissions received through groups and inherited from parent objects. A broad `SELECT` on the schema could also expose the underlying table.

| Other privilege | What it allows |
|---|---|
| `MODIFY` | Change table data |
| `READ VOLUME`, `WRITE VOLUME` | Read or write files |
| `MANAGE` | Manage an object and its grants |

## Where did the numbers come from?

**Lineage** traces the data behind a result. Here the view groups orders by city, then a report table keeps just the city and revenue.

```mermaid
flowchart LR
    O["orders"] --> V["city_sales"] --> R["city_report"]
```

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

> [!CAUTION]
> Use your own isolated practice account. The built-in group `account users` includes everyone in the account. In a shared account, use a specific group. The revoke cell removes the view grant only. The catalog grant can remain after cleanup.

## Exercise

### Step 1 — Build a table and a safe view

**Work in** · Notebook · **Cells 01–02**

The view groups by city and leaves emails out. A user with `SELECT` on the view does not need `SELECT` on the table.

1. Run **Cell 01 · Create orders with email addresses**

```sql
CREATE SCHEMA IF NOT EXISTS workspace.tg117_0303;

CREATE OR REPLACE TABLE workspace.tg117_0303.orders AS
SELECT * FROM VALUES
  ('O1', 'asha@example.com', 'Pune', 1500),
  ('O2', 'ravi@example.com', 'Delhi', 500),
  ('O3', 'john@example.com', 'Pune', 9000)
AS t(order_id, email, city, amount);
```

2. Run **Cell 02 · Create the totals view**

```sql
CREATE OR REPLACE VIEW workspace.tg117_0303.city_sales AS
SELECT city, COUNT(*) AS orders, SUM(amount) AS revenue
FROM workspace.tg117_0303.orders
GROUP BY city;

SELECT * FROM workspace.tg117_0303.city_sales ORDER BY city;
```

**Expected:** Delhi 1 order, 500. Pune 2 orders, 10500.

### Step 2 — Grant only what is needed

**Work in** · Notebook · **Cells 03–05**, then Catalog Explorer

1. Run **Cell 03 · Grant access to the view**

```sql
GRANT USE CATALOG ON CATALOG workspace TO `account users`;
GRANT USE SCHEMA ON SCHEMA workspace.tg117_0303 TO `account users`;
GRANT SELECT ON VIEW workspace.tg117_0303.city_sales TO `account users`;
```

2. Run **Cell 04 · Show the grants**

```sql
SHOW GRANTS ON VIEW workspace.tg117_0303.city_sales;
SHOW GRANTS ON TABLE workspace.tg117_0303.orders;
```

**Expected:** the view lists `account users` with `SELECT`. The table shows no `SELECT` for that group.

You own both objects. This check shows the grants. Testing what another user can read requires a separate identity with only those grants.

3. Run **Cell 05 · Revoke the view access**

```sql
REVOKE SELECT ON VIEW workspace.tg117_0303.city_sales FROM `account users`;
```

> [!IMPORTANT]
> Grant to groups, not to single people. When someone joins or leaves a team, you change the group, not every table.

4. In the left sidebar, click **Catalog**, and open `workspace`, `tg117_0303`, `city_sales`.
5. Open the **Permissions** tab.

**Expected:** the direct `SELECT` grant from Cell 03 is gone. **Grant** and **Revoke** let you change permissions from this screen.

Each object has an **owner**, shown on the **Overview** tab. The owner can read it and can grant access to it.

### Step 3 — Trace the lineage

**Work in** · Notebook · **Cell 06**, then Catalog Explorer

Unity Catalog records lineage when a query builds one object from another.

1. Run **Cell 06 · Build a table from the view**

```sql
CREATE OR REPLACE TABLE workspace.tg117_0303.city_report AS
SELECT city, revenue FROM workspace.tg117_0303.city_sales;
```

2. In the left sidebar, click **Catalog**, and open `workspace`, `tg117_0303`, `city_report`.
3. Open the **Lineage** tab.
4. Click **See lineage graph**.

**Expected:** `orders` flows to `city_sales`, which flows to `city_report`. Lineage can take a few minutes to appear; refresh if it is empty.

**Check your result.** Access answers "who can read this". Lineage answers "where did this come from, and what breaks if the source changes".

<details>
<summary><b>Restart the lab</b></summary>

Run this cell, then start again at Step 1.

**Cell 07 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS workspace.tg117_0303 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>Row filters and column masks</b></summary>

A **column mask** changes what a column shows to some users. A **row filter** hides rows from some users. Both are SQL functions attached to a table.

```sql
CREATE OR REPLACE FUNCTION workspace.tg117_0303.mask_email(email STRING)
RETURN CASE WHEN is_account_group_member('pii_readers') THEN email ELSE '***' END;

ALTER TABLE workspace.tg117_0303.orders ALTER COLUMN email SET MASK workspace.tg117_0303.mask_email;
```

</details>

<details>
<summary><b>Discovery and lineage as data</b></summary>

Search at the top of the workspace finds tables by name and comment, and only shows what you may see. Lineage is also stored in the system table `system.access.table_lineage`, when the system schema is enabled.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. Which three privileges does a reader need?
2. Why did the analysts not need `SELECT` on `orders`?
3. What does lineage help you decide before changing a column?

</details>

<details>
<summary><b>Do grants on a schema apply to new tables?</b></summary>

An inheritable privilege such as `SELECT` applies to existing and future tables in that schema. Readers also need access to the parent catalog and schema.

</details>

## References

- [Manage privileges](https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/)
- [Data lineage](https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-lineage)
- [Row filters and column masks](https://docs.databricks.com/aws/en/data-governance/unity-catalog/filters-and-masks)

---

[Course map](../../../README.md) · **Next** · [04.01 — Delta Lake fundamentals](../../04_delta_lake/01_delta_lake_fundamentals/lesson.md)
