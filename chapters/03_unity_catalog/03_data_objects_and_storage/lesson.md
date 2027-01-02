# 03.03 — Data objects and storage

**Managed objects · Free Edition**

**External objects · Paid Azure Databricks**

## What does Unity Catalog manage?

A **table** gives you rows to query. A **volume** gives you a place to work with files. A **view** saves a query that runs when you read it.

For tables and volumes, decide who controls the files. With **managed** storage, Unity Catalog chooses where to put the files and handles cleanup. With **external** storage, you choose a cloud folder and control how long its files stay there.

| Data you need | Managed by Unity Catalog | External storage you control |
|---|---|---|
| Structured rows, queried by name | **Managed table** (Delta by default) | **External table** |
| Files, read by path | **Managed volume** | **External volume** |

A **volume** can hold CSV, JSON, Parquet, images or documents. Use `/Volumes/catalog/schema/volume/file` to read a file.

For a new table that Databricks will maintain, choose managed storage. For a folder another tool already uses, choose external storage so the files can stay there after you drop the object.

## Three objects, three different roles

```mermaid
flowchart TD
    F["landing / orders.csv · 3 rows"] -->|Load| T["orders · 3 rows"]
    T -->|Insert O4| U["orders · 4 rows"]
    U -->|Filter Pune| V["pune_orders · 3 rows"]
```

The view reads the table each time. The file keeps its original three rows.

## What you need

- **Part A** uses Free Edition. **Part B** uses paid Azure Databricks, Unity Catalog and Azure Data Lake Storage Gen2 (ADLS Gen2). Compute and storage can incur charges.
- You can run either part on its own. Open a new Python notebook on compute that supports Unity Catalog volumes. Switch SQL cells to **SQL**. Run one cell at a time.

### Create `lab_0303` in Catalog Explorer

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_0303` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_0303`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If Azure requires a storage path, use a separate managed storage folder approved by your admin. You need `CREATE MANAGED STORAGE` on its external location.

If you change workspaces, check that `lab_0303` exists in the new workspace. In Azure, keep the catalog’s managed storage separate from the external folders in Part B.

## Exercise — Part A · Managed storage

### Step 1 — Put a file in a managed volume

**Work in** · Notebook · **Cells 01–02**, then Catalog Explorer

Start with a CSV file. The volume lets you read it by path before you create any tables.

1. Run **Cell 01**. It creates the schema and volume, and writes a CSV file with 3 orders.

**Cell 01 · Create a volume and a file**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS lab_0303.tg117_0303")
spark.sql("CREATE VOLUME IF NOT EXISTS lab_0303.tg117_0303.landing")

path = "/Volumes/lab_0303/tg117_0303/landing/orders.csv"
dbutils.fs.put(path, "order_id,city,amount\nO1,Pune,1500\nO2,Delhi,500\nO3,Pune,9000\n", True)
```

2. Run **Cell 02 · Read the file**

```python
display(spark.read.option("header", True).csv(path))
```

**Expected:** 3 rows.

3. In the left sidebar, click **Catalog**, and open `lab_0303`, `tg117_0303`, **Volumes**, `landing`.

**Expected:** the file `orders.csv`. On this screen you can also upload files with **Upload to this volume**.

### Step 2 — Create a table and a view

**Work in** · Notebook · **Cells 03–05**

The table is a copy of the file's rows, stored by Unity Catalog. The view saves the query for Pune orders. Will it include a new Pune order when you read it again?

1. Run **Cell 03 · Create a table and a view**

```sql
CREATE OR REPLACE TABLE lab_0303.tg117_0303.orders AS
SELECT order_id, city, CAST(amount AS INT) AS amount
FROM read_files('/Volumes/lab_0303/tg117_0303/landing/orders.csv', format => 'csv', header => true);

CREATE OR REPLACE VIEW lab_0303.tg117_0303.pune_orders AS
SELECT * FROM lab_0303.tg117_0303.orders WHERE city = 'Pune';
```

2. Run **Cell 04 · Add an order and read the view**

```sql
INSERT INTO lab_0303.tg117_0303.orders VALUES ('O4', 'Pune', 700);

SELECT COUNT(*) AS rows, SUM(amount) AS total FROM lab_0303.tg117_0303.pune_orders;
```

**Expected:** 3 rows, total 11200. The view ran its query again, so it sees the new order.

3. Run **Cell 05 · Describe the table**

```sql
DESCRIBE TABLE EXTENDED lab_0303.tg117_0303.orders;
```

**Expected:** a `Type` row with `MANAGED`.

### Step 3 — Drop the table and see what remains

**Work in** · Notebook · **Cells 06–08**

Predict which object still works after the drop. **The view query in Cell 07 is meant to fail.**

1. Run **Cell 06 · Drop the managed table**

```sql
DROP TABLE lab_0303.tg117_0303.orders;
```

2. Run **Cell 07 · Read the view**

```sql
SELECT * FROM lab_0303.tg117_0303.pune_orders;
```

**Expected:** an error that the view depends on something that does not exist (`UC_DEPENDENCY_DOES_NOT_EXIST`). The view still exists, but its source does not.

3. Run **Cell 08 · Read the file again**

```python
print(spark.read.option("header", True).csv(path).count())
```

**Expected:** 3. Only the table received `O4`.

![After dropping orders, the CSV still holds O1 to O3. The Pune view still exists but has lost its source.](assets/drop-result.svg)

> [!TIP]
> `DROP TABLE` doesn't delete a managed table's files at once. By default you can recover the table for 7 days with `UNDROP TABLE lab_0303.tg117_0303.orders;`.

<details>
<summary><b>Restart the lab</b></summary>

Run this in the workspace used for Part A. Dropping the managed volume also removes access to its practice CSV. Start again at Step 1.

**Cell 09 · Remove the managed objects**

```sql
DROP VIEW IF EXISTS lab_0303.tg117_0303.pune_orders;
DROP TABLE IF EXISTS lab_0303.tg117_0303.orders;
DROP VOLUME IF EXISTS lab_0303.tg117_0303.landing;
```

</details>

## Exercise — Part B · External storage on Azure

Here the files belong to your Azure storage account. You will give a CSV folder and a Delta table two separate names in Unity Catalog. Then you will remove both names and check which files remain.

### How does Databricks reach Azure storage?

An **Access Connector for Azure Databricks** has a managed identity. Azure checks that identity when Databricks requests a file. You can keep passwords and keys out of the notebook.

A **storage credential** tells Unity Catalog which identity to use. An **external location** pairs that credential with a cloud path. Unity Catalog controls who can create objects there.

```mermaid
flowchart TD
    A["Azure Access Connector<br/>System-assigned managed identity"] -->|Referenced by| B["Storage credential"]
    B --> C["External location"]
    D["ADLS Gen2 folder<br/>tg117_0303"] --> C
    C --> E["External volume<br/>landing/"]
    C --> F["External Delta table<br/>tables/orders/"]
```

### Step 1 — Choose an empty practice folder

Use a writable external location that covers the folder below. If one already covers the parent path, reuse it. Ask the owner for a fresh subfolder for this lab.

```text
abfss://<container>@<storage-account>.dfs.core.windows.net/tg117_0303
```

Replace both placeholders in the SQL below. If your approved folder has a different prefix, use that same prefix for both paths. Keep `landing/` and `tables/orders/` separate. A table cannot live inside a volume.

<details>
<summary><b>Set up the connector and external location once, if needed</b></summary>

**In the Azure portal**

1. Use a dedicated practice container in an ADLS Gen2 storage account with hierarchical namespace enabled. Check that the storage network rules allow access from your workspace.
2. Choose **Create a resource** → **Access Connector for Azure Databricks** → **Create**. Choose the resource group, a name and the storage account’s region. Enable the **system-assigned** managed identity. Choose **Review + create** → **Create**. You need Contributor or Owner on the resource group.
3. Open the connector and copy its **Resource ID** privately for the credential step.
4. Ask an Azure admin who can assign roles to give the connector **Storage Blob Delegator** on the storage account and **Storage Blob Data Contributor** on the practice container. At each scope, open **Access control (IAM)** → **Add role assignment**, choose the role, then **Managed identity** → **Select members** → **Access connector for Azure Databricks**. Select the connector and complete the assignment.

**In Azure Databricks**

1. The admin needs `CREATE STORAGE CREDENTIAL` on the metastore and permission to use the connector. Creating the location requires `CREATE EXTERNAL LOCATION` on the metastore and the credential.
2. Open **Catalog** → **+** → **Create a credential**. Choose **Azure Managed Identity**, name it `tg117_0303_cred` and paste the connector’s Resource ID into **Access Connector ID**. Leave the user-assigned identity field empty and create the credential.
3. Open **Catalog** → **+** → **Create an external location**. Enter `tg117_0303_files`, choose **Azure Data Lake Storage**, and enter the folder URL above. Select `tg117_0303_cred` and allow writes. File events can be enabled by default. Turn them off for this batch exercise if the connector has only the two storage roles above.
4. Create the location, open **Permissions** and grant the two external object privileges below to the lab user. Test the connection. Resolve any read or write failure before continuing. Check the role assignments, storage network rules and folder path first.

</details>

**Check your access** · Use the same account to create and read both objects.

| Where | Privileges for this exercise |
|---|---|
| Catalog | `USE CATALOG` and `CREATE SCHEMA` |
| Schema | `USE SCHEMA`, `CREATE VOLUME` and `CREATE TABLE` |
| External location | `CREATE EXTERNAL VOLUME` and `CREATE EXTERNAL TABLE` |

### Step 2 — Write a CSV through an external volume

**Azure 01 · Register the landing folder** · SQL

```sql
CREATE SCHEMA IF NOT EXISTS lab_0303.tg117_0303;

CREATE EXTERNAL VOLUME lab_0303.tg117_0303.external_landing
LOCATION 'abfss://<container>@<storage-account>.dfs.core.windows.net/tg117_0303/landing';
```

**Azure 02 · Write three rows** · Python

```python
csv_path = "/Volumes/lab_0303/tg117_0303/external_landing/orders.csv"
data = "order_id,city,amount\nO1,Pune,1500\nO2,Delhi,500\nO3,Pune,9000\n"
dbutils.fs.put(csv_path, data, False)
display(spark.read.option("header", True).csv(csv_path))
```

**Expected** · Three rows. Open **Catalog** → `lab_0303` → `tg117_0303` → **Volumes** → `external_landing`. Look for `orders.csv`. On the volume’s **Overview** tab, check that the type is external and the path ends in `landing`. A second write stops if that file already exists.

### Step 3 — Load the rows into a separate external table

**Azure 03 · Create the Delta table and load the file** · SQL

```sql
CREATE TABLE lab_0303.tg117_0303.external_orders (
  order_id STRING, city STRING, amount INT
) USING DELTA
LOCATION 'abfss://<container>@<storage-account>.dfs.core.windows.net/tg117_0303/tables/orders';

INSERT INTO lab_0303.tg117_0303.external_orders
SELECT order_id, city, CAST(amount AS INT)
FROM read_files('/Volumes/lab_0303/tg117_0303/external_landing/orders.csv',
                format => 'csv', header => true);
```

**Azure 04 · Check the storage type and the total** · SQL

```sql
DESCRIBE TABLE EXTENDED lab_0303.tg117_0303.external_orders;

SELECT COUNT(*) AS order_count, SUM(amount) AS total
FROM lab_0303.tg117_0303.external_orders;
```

**Expected** · Run the statements separately to see each result. The table type is `EXTERNAL`. The query returns **3 orders** and **11,000**.

```mermaid
flowchart TD
    A["Volume path<br/>external_landing/orders.csv"] --> B["Read three rows"]
    B --> C["Delta table<br/>external_orders"]
    A -.-> D["Azure · landing/orders.csv"]
    C -.-> E["Azure · tables/orders/<br/>Data files and Delta log"]
```

### Step 4 — Remove the names and check the files

**Azure 05 · Drop only the two external objects** · SQL

```sql
DROP TABLE lab_0303.tg117_0303.external_orders;
DROP VOLUME lab_0303.tg117_0303.external_landing;
```

Refresh Catalog Explorer. Both names disappear. In the Azure portal, a user with permission to browse the container can open **Storage account** → **Containers** → the practice container → `tg117_0303`.

| Folder | What remains after the drop |
|---|---|
| `landing/` | The original `orders.csv` |
| `tables/orders/` | Delta data files and the `_delta_log` folder |

You can also check from Databricks by registering the same Delta folder again.

**Azure 06 · Read the saved table without another insert** · SQL

```sql
CREATE TABLE lab_0303.tg117_0303.external_orders USING DELTA
LOCATION 'abfss://<container>@<storage-account>.dfs.core.windows.net/tg117_0303/tables/orders';

SELECT COUNT(*) AS order_count, SUM(amount) AS total
FROM lab_0303.tg117_0303.external_orders;
```

**Expected** · The same **3 orders** and **11,000**. The Delta log tells Databricks which files belong to this table.

<details>
<summary><b>Clean up the Azure exercise</b></summary>

```sql
DROP TABLE IF EXISTS lab_0303.tg117_0303.external_orders;
DROP VOLUME IF EXISTS lab_0303.tg117_0303.external_landing;
```

For another run, use a fresh practice folder. Running the insert again on existing Delta data would add duplicate rows.

Once no other objects use the files, ask the storage owner to remove only the two practice folders. If the location, credential and connector were created solely for this lab, the admin can remove them in that order, removing the Azure role assignments before deleting the connector. Keep shared resources. Stop any dedicated lab compute.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. What does a view store?
2. After `DROP TABLE` on an external table, what happens to the files?
3. When would you use a volume instead of a table?

</details>

<details>
<summary><b>What is a materialized view?</b></summary>

It stores the result of its query and refreshes it, unlike a normal view.

</details>

## References

- [Create a catalog](https://learn.microsoft.com/en-us/azure/databricks/catalogs/create-catalog)
- [Azure managed identities and access connectors](https://learn.microsoft.com/en-us/azure/databricks/connect/unity-catalog/cloud-storage/azure-managed-identities)
- [Connect ADLS Gen2 to Unity Catalog](https://learn.microsoft.com/en-us/azure/databricks/connect/unity-catalog/cloud-storage/external-locations)
- [Volume paths](https://learn.microsoft.com/en-us/azure/databricks/volumes/paths) · [External tables](https://learn.microsoft.com/en-us/azure/databricks/tables/external)
- [Managed tables](https://docs.databricks.com/aws/en/tables/managed)
- [Volumes](https://docs.databricks.com/aws/en/volumes/)
- [External locations](https://docs.databricks.com/aws/en/connect/unity-catalog/cloud-storage/external-locations)
- [read_files](https://docs.databricks.com/aws/en/sql/language-manual/functions/read_files)

---

[Course map](../../../README.md) · **Next** · [03.04 — Governance and lineage](../04_governance_and_lineage/lesson.md)
