# 03.04 — Governance and lineage

**Paid Azure Databricks · Unity Catalog · SQL warehouse**

## What can a reader see?

**Data governance** helps you decide who can use data and what they can do with it. **Lineage** shows where the data came from and which results use it.

Suppose a table holds an order ID, a contact ID, a city and an amount. A reader needs only the total for each city. A **view** can group the orders and leave the contact IDs out.

```mermaid
flowchart TD
    A["Orders table<br/>3 rows with contact IDs"] --> B["City sales view<br/>2 totals without contact IDs"]
    R["Reader"] -->|Can query| B
    R -.->|Access denied| A
    style B fill:#d6f1e9,stroke:#20776c,color:#12344b
    style A fill:#fce3da,stroke:#b05a3a,color:#7d301a
```

## How does the reader get access?

A **privilege** is permission to do something. A **grant** gives that privilege to a user, a group or an application identity. The recipient is called a **principal**.

Give the permissions to a group. When a new person joins that group, they receive the same access.

```mermaid
flowchart TD
    A["Microsoft Entra ID user"] -->|Member of| B["Account group<br/>tg117_0304_readers"]
    B --> C["USE CATALOG<br/>lab_0304"]
    C --> D["USE SCHEMA<br/>tg117_0304"]
    D --> E["SELECT<br/>city_sales"]
```

| Permission | What the reader can do |
|---|---|
| `USE CATALOG` | Use the catalog that contains the schema |
| `USE SCHEMA` | Use the schema that contains the view |
| `SELECT` on the view | Read the city totals |

On a SQL warehouse, Unity Catalog checks the **view owner’s** access to the source table. The reader needs access to the view and its parent schema and catalog. The owner must keep access to the source.

## What you need

Use a paid Azure Databricks workspace with Unity Catalog and identity federation. Open **SQL Editor** in two separate browser profiles. Each person signs in with their own Microsoft Entra ID account. Both need workspace access, Databricks SQL access and **Can use** on a SQL warehouse. Compute can incur charges.

| Profile | Role in the exercise |
|---|---|
| **Owner** | Creates a private catalog, builds the objects and grants access |
| **Reader** | A regular user with no admin role, ownership or previous access to the lab data |

### Owner · Create `lab_0304` in Catalog Explorer

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_0304` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_0304`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If Azure requires a storage path, use a separate managed storage folder approved by your admin. You need `CREATE MANAGED STORAGE` on its external location.

### Set up the reader group

Ask a workspace admin to set this up once. The group must be an **account group**. A workspace-local group cannot receive Unity Catalog permissions.

1. In **Settings** → **Identity and access** → **Users** → **Manage**, confirm that both Entra users can access the workspace. Use **Add user** for a missing user through your organization’s identity setup.
2. Open **Identity and access** → **Groups** → **Manage** → **Add group** → **Add new**. Name the group `tg117_0304_readers`, select only the needed entitlements and click **Add**.
3. Open that group → **Members** → **Add members**. Select the reader, then **Confirm**. Keep the owner outside the group.

If your organization manages the group in Microsoft Entra ID, add the reader there and assign the synced group to the workspace. Use that group instead of creating a second one with the same name.

## Exercise

### Step 1 — Confirm the reader’s identity

**Reader · SQL Editor**

```sql
SELECT is_account_group_member('tg117_0304_readers') AS in_reader_group;
```

**Expected** · `true`. If you see `false`, check the profile and group membership. Allow time for identity changes to sync before continuing.

### Step 2 — Create the source table and totals view

**Owner · SQL Editor**

```sql
CREATE SCHEMA IF NOT EXISTS lab_0304.tg117_0304;

CREATE OR REPLACE TABLE lab_0304.tg117_0304.orders AS
SELECT * FROM VALUES
  ('O1', 'C01', 'Pune', 1500),
  ('O2', 'C02', 'Delhi', 500),
  ('O3', 'C03', 'Pune', 9000)
AS t(order_id, contact_id, city, amount);

CREATE OR REPLACE VIEW lab_0304.tg117_0304.city_sales AS
SELECT city, COUNT(*) AS orders, SUM(amount) AS revenue
FROM lab_0304.tg117_0304.orders
GROUP BY city;
```

In **Catalog**, open `lab_0304` → `tg117_0304` → `city_sales`. On **Overview**, check the owner. On **Permissions**, check for existing grants.

### Step 3 — Give the group access to the view

**Owner · SQL Editor**

```sql
GRANT USE CATALOG ON CATALOG lab_0304 TO `tg117_0304_readers`;
GRANT USE SCHEMA ON SCHEMA lab_0304.tg117_0304 TO `tg117_0304_readers`;
GRANT SELECT ON VIEW lab_0304.tg117_0304.city_sales TO `tg117_0304_readers`;
```

Run each check separately.

```sql
SHOW GRANTS ON VIEW lab_0304.tg117_0304.city_sales;
SHOW GRANTS ON TABLE lab_0304.tg117_0304.orders;
```

**Expected** · The group has `SELECT` on `city_sales`. It has no grant to read `orders`. Now test what the reader can actually see.

### Step 4 — Try both queries as the reader

**Reader · SQL Editor** · Run the view query first.

```sql
SELECT * FROM lab_0304.tg117_0304.city_sales ORDER BY city;
```

| city | orders | revenue |
|---|---:|---:|
| Delhi | 1 | 500 |
| Pune | 2 | 10,500 |

Now try to read a contact ID directly.

```sql
SELECT contact_id FROM lab_0304.tg117_0304.orders;
```

**Expected** · Access is denied. If the query returns rows, check whether you are using the owner’s profile. Then check for `SELECT` inherited from the catalog, the schema or another group. Use an isolated reader for the test. Leave unrelated grants in place.

### Step 5 — Remove one grant and try again

**Owner · SQL Editor**

```sql
REVOKE SELECT ON VIEW lab_0304.tg117_0304.city_sales FROM `tg117_0304_readers`;
```

**Reader** · Run the first query in Step 4 again. Check the new result, since the editor may still show a previous result.

| Reader’s query | After the grant | After the revoke |
|---|---|---|
| Read `city_sales` | Two city totals | Access denied |
| Read `orders` | Access denied | Access denied |

If you can still read the view, check the reader’s other groups and any inherited grants on the schema or catalog.

The reader still has both `USE` privileges. Those alone cannot read rows. A revoke removes only the specified grant. Other sources of access still apply.

### Step 6 — Trace the report back to the orders

**Owner · SQL Editor**

```sql
CREATE OR REPLACE TABLE lab_0304.tg117_0304.city_report AS
SELECT city, revenue FROM lab_0304.tg117_0304.city_sales;
```

Open **Catalog** → `lab_0304` → `tg117_0304` → `city_report` → **Lineage**. Open the lineage graph and expand the upstream objects.

```mermaid
flowchart LR
    A["orders<br/>3 orders"] --> B["city_sales<br/>2 cities"]
    B --> C["city_report<br/>2 totals"]
```

**Expected** · Follow the report back through the view to the source table. If the graph is empty, wait a few minutes and refresh. Before changing `amount`, check which downstream results use it.

<details>
<summary><b>Clean up the lab</b></summary>

As the owner, remove the grants created for this exercise and drop the three practice objects. If you stopped before Step 5, run its revoke first.

```sql
REVOKE USE SCHEMA ON SCHEMA lab_0304.tg117_0304 FROM `tg117_0304_readers`;
REVOKE USE CATALOG ON CATALOG lab_0304 FROM `tg117_0304_readers`;

DROP TABLE IF EXISTS lab_0304.tg117_0304.city_report;
DROP VIEW IF EXISTS lab_0304.tg117_0304.city_sales;
DROP TABLE IF EXISTS lab_0304.tg117_0304.orders;
DROP SCHEMA IF EXISTS lab_0304.tg117_0304 RESTRICT;
```

Have the admin remove only temporary lab memberships at their source. Keep existing groups and users. Stop the warehouse if it was dedicated to this exercise.

</details>

## Go deeper

<details>
<summary><b>What else can Unity Catalog control?</b></summary>

`MODIFY` allows changes to table data. `READ VOLUME` and `WRITE VOLUME` control file access. A **column mask** can hide part of a value, and a **row filter** can limit which rows a person sees. Search in Catalog Explorer to discover objects and check their descriptions and owners.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. Why do both profiles need warehouse access?
2. Which grant lets the reader see city totals without seeing contact IDs?
3. How could the reader still have access after a revoke?
4. Where would you check the impact of changing a source column?

</details>

## References

- [Create a catalog](https://learn.microsoft.com/en-us/azure/databricks/catalogs/create-catalog)
- [Manage groups](https://learn.microsoft.com/en-us/azure/databricks/admin/users-groups/manage-groups) · [Microsoft Entra ID integration](https://learn.microsoft.com/en-us/azure/databricks/admin/users-groups/automatic-identity-management)
- [View permissions](https://learn.microsoft.com/en-us/azure/databricks/views/) · [Manage privileges](https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/manage-privileges/)
- [Data lineage](https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/data-lineage)

---

[Course map](../../../README.md) · **Next** · [04.01 — Delta Lake fundamentals](../../04_delta_lake/01_delta_lake_fundamentals/lesson.md)
