# 03.03 — Governance and lineage

**Free Edition**

## Who can see customer emails?

An analyst needs sales totals. The only table holds 3 orders with customer email addresses, so granting it would expose all 3 emails. How do you give access to exactly what a person needs, and show where the numbers came from?

| What the analyst needs | What the table also holds |
|---|---|
| Totals by city | Customer email addresses |

## The big picture

Unity Catalog controls access with **privileges** that are **granted** on **objects** to **principals**: users, service principals, or groups. **Lineage** is the record of which data was built from which.

```mermaid
flowchart LR
    O["orders: with emails"] --> V["city_sales view: totals only"] --> A["Analysts group: SELECT"]
```

To read a table or view, a principal needs all three:

| Privilege | On |
|---|---|
| `USE CATALOG` | The catalog |
| `USE SCHEMA` | The schema |
| `SELECT` | The table or view, or a parent of it |

```mermaid
flowchart LR
    P["Who: user, group, service principal"] --> G["Privilege"] --> O["On: catalog, schema, table, view, volume"]
```

| Privilege | Allows |
|---|---|
| `SELECT` | Read a table or view |
| `MODIFY` | Change a table's data |
| `READ VOLUME`, `WRITE VOLUME` | Read or write files in a volume |
| `MANAGE` | Manage grants and the object itself |

A privilege granted on a catalog or schema is inherited by what is inside it. Give each group the least it needs.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

The grants below go to the built-in group `account users`, which means everyone in the account. Use your own practice workspace: on a shared one, this gives everyone access. In real work you grant to a specific group.

---

## Exercise

### Step 1 — Build a table and a safe view

**Work in** · Notebook · **Cells 01–02**

The view groups by city and leaves emails out. A user with `SELECT` on the view does not need `SELECT` on the table.

1. Run **Cell 01**. It creates the orders table.

**Cell 01 · Create orders with email addresses**

```sql
CREATE SCHEMA IF NOT EXISTS workspace.tg117_0303;

CREATE OR REPLACE TABLE workspace.tg117_0303.orders AS
SELECT * FROM VALUES
  ('O1', 'asha@example.com', 'Pune', 1500),
  ('O2', 'ravi@example.com', 'Delhi', 500),
  ('O3', 'john@example.com', 'Pune', 9000)
AS t(order_id, email, city, amount);
```

2. Run **Cell 02**. It creates the view.

**Cell 02 · Create the totals view**

```sql
CREATE OR REPLACE VIEW workspace.tg117_0303.city_sales AS
SELECT city, COUNT(*) AS orders, SUM(amount) AS revenue
FROM workspace.tg117_0303.orders
GROUP BY city;

SELECT * FROM workspace.tg117_0303.city_sales ORDER BY city;
```

**Expected:** Delhi 1 order, 500. Pune 2 orders, 10500.

### Step 2 — Grant only what is needed

**Work in** · Notebook · **Cells 03–05**

1. Run **Cell 03**. It grants the three privileges on the view, not on the table.

**Cell 03 · Grant access to the view**

```sql
GRANT USE CATALOG ON CATALOG workspace TO `account users`;
GRANT USE SCHEMA ON SCHEMA workspace.tg117_0303 TO `account users`;
GRANT SELECT ON VIEW workspace.tg117_0303.city_sales TO `account users`;
```

2. Run **Cell 04**. It lists the grants on the view and on the table.

**Cell 04 · Show the grants**

```sql
SHOW GRANTS ON VIEW workspace.tg117_0303.city_sales;
SHOW GRANTS ON TABLE workspace.tg117_0303.orders;
```

**Expected:** the view lists `account users` with `SELECT`. The table shows no `SELECT` for that group.

This shows which grants exist. It doesn't prove that another user is blocked, because you own both objects. To prove that, sign in as a user who has only these grants.

3. Run **Cell 05**. It takes the access away again.

**Cell 05 · Revoke the view access**

```sql
REVOKE SELECT ON VIEW workspace.tg117_0303.city_sales FROM `account users`;
```

> [!IMPORTANT]
> Grant to groups, not to single people. When someone joins or leaves a team, you change the group, not every table.

4. In the left sidebar, click **Catalog**, and open `workspace`, `tg117_0303`, `city_sales`.
5. Open the **Permissions** tab.

**Expected:** the current grants on the view. **Grant** and **Revoke** buttons do the same as the SQL.

Each object has an **owner**, shown on the **Overview** tab. The owner can read it and can grant access to it.

### Step 3 — Trace the lineage

**Work in** · Notebook · **Cell 06**, then Catalog Explorer

Unity Catalog records lineage when a query builds one object from another.

1. Run **Cell 06**. It builds a second table from the view.

**Cell 06 · Build a table from the view**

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

## Check your understanding

1. Which three privileges does a reader need?
2. Why did the analysts not need `SELECT` on `orders`?
3. What does lineage help you decide before changing a column?

## FAQ

<details>
<summary><b>Do grants on a schema apply to new tables?</b></summary>

Yes. A privilege on a catalog or schema is inherited by everything inside it, including objects created later.

</details>

## References

- [Manage privileges](https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/)
- [Data lineage](https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-lineage)
- [Row filters and column masks](https://docs.databricks.com/aws/en/data-governance/unity-catalog/filters-and-masks)
