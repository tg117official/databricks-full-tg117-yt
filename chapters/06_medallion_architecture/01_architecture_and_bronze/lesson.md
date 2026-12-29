# 06.01 — Architecture and Bronze layer

**Free Edition**

## The same file, loaded twice

EcomSphere receives customers, products, and order lines as CSV files. A plain append of the orders file works the first time and doubles the data on a rerun. How do you load raw files so that you can rerun safely and still trace every row?

| Orders load | Rows in the file | Rows in the table |
|---|---:|---:|
| First run | 1,030 | 1,030 |
| Second run with a plain append | 1,030 | 2,060 |

## The big picture

The course uses three layers. You build the first one, Bronze, in this lesson.

```mermaid
flowchart LR
    A["CSV files in a volume"] --> B["Bronze: raw and traceable"] --> C["Silver: cleaned and checked"] --> D["Gold: ready for reports"]
```

| Layer | What it holds | What it does not do |
|---|---|---|
| **Bronze** | Source rows as they arrived, plus when and where they came from | No cleaning, no removing rows |
| **Silver** | Validated rows; invalid rows are set aside | No business summaries |
| **Gold** | Tables shaped for business questions | No raw data |

| Where you work | What you do there |
|---|---|
| **Notebook** | A page of code cells. You run all the code here. |
| **Volume** | A governed folder for files in Unity Catalog. You upload the CSV files here. |

**The project.** EcomSphere sells products online. Its team wants trusted daily revenue by city and category.

```mermaid
flowchart LR
    C["customers: one row per customer"] -->|customer_id| O["orders: one row per order line"]
    P["products: one row per product"] -->|product_id| O
```

One order can have several **order lines**, one for each product in it. Bronze keeps every value as text, so a bad value is stored as it arrived instead of being lost.

## What you need

- A Databricks Free Edition workspace.
- Three files from this repository: [customers.csv](../../../projects/ecomsphere/datasets/customers.csv), [products.csv](../../../projects/ecomsphere/datasets/products.csv), and [orders.csv](../../../projects/ecomsphere/datasets/orders.csv).
- A new notebook. For a cell marked SQL below, switch the cell language to **SQL**.

Free Edition has a daily usage quota. If compute stops, continue after the quota resets.

---

## Exercise

### Step 1 — Set up the project

**Work in** · Notebook for **Cells 01–03**, upload screen for the files

You create one schema for each layer, a volume, and one folder for each source. Each folder feeds one table, so a file can't land in the wrong table by accident of its name.

1. Download the three CSV files. On GitHub, open each file and use **Download raw file**.
2. Run **Cell 01** in the notebook. It creates the schemas and the volume.

**Cell 01 · Create the schemas and the volume**

```python
for schema in ["ecomsphere_raw", "ecomsphere_bronze", "ecomsphere_silver", "ecomsphere_gold"]:
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS workspace.{schema}")
spark.sql("CREATE VOLUME IF NOT EXISTS workspace.ecomsphere_raw.source_files")
```

3. Run **Cell 02**. It creates the three folders.

**Cell 02 · Create one folder for each source**

```python
root = "/Volumes/workspace/ecomsphere_raw/source_files"
for source in ["customers", "products", "orders"]:
    dbutils.fs.mkdirs(f"{root}/{source}")
```

4. In the left sidebar, click **New**, then **Add or upload data**.
5. Click **Upload files to a volume**.
6. Upload `customers.csv`:

   | Field | Value |
   |---|---|
   | **Files** | `customers.csv` |
   | **Destination volume** | `/Volumes/workspace/ecomsphere_raw/source_files/customers` |

7. Upload `products.csv` the same way, to `/Volumes/workspace/ecomsphere_raw/source_files/products`.
8. Upload `orders.csv` the same way, to `/Volumes/workspace/ecomsphere_raw/source_files/orders`.
9. Run **Cell 03** in the notebook. It counts the rows in each folder.

**Cell 03 · Check the uploaded files**

```python
for source, expected in [("customers", 105), ("products", 52), ("orders", 1030)]:
    rows = spark.read.option("header", True).csv(f"{root}/{source}").count()
    print(source, rows, "OK" if rows == expected else f"expected {expected}")
```

**Expected:** `customers 105 OK`, `products 52 OK`, and `orders 1030 OK`.

### Step 2 — Approach 1: let Spark guess the types

**Work in** · Notebook · **Cell 04**

The quick way is to ask Spark to infer the column types and save the result. You start with the 1,030 order lines. Compare the types with what you would expect for a date and a price.

1. Run **Cell 04**. It reads the orders file, saves a practice table, and prints the column types.

**Cell 04 · Load orders with inferred types**

```python
orders = (spark.read
          .option("header", True)
          .option("inferSchema", True)
          .csv("/Volumes/workspace/ecomsphere_raw/source_files/orders"))

orders.write.mode("overwrite").saveAsTable("workspace.ecomsphere_bronze.orders_inferred")
orders.printSchema()
```

**Expected:** `order_ts` is a string because some values are not real dates. `unit_price` is a double, which is a poor type for money.

The types depend on whatever the file holds that day. The table also can't tell you which file a row came from or when it arrived.

### Step 3 — Approach 2: fix the types and add metadata

**Work in** · Notebook · **Cells 05–07**

Bronze keeps every value as a string, so a bad value can't change the schema or stop the load. Two extra columns record the load: `_ingest_ts` is the load time and `_source_file` is the file path. You then run the load twice.

1. Run **Cell 05**. It removes the practice table, so the counts start from zero.

**Cell 05 · Reset the append practice table**

```python
spark.sql("DROP TABLE IF EXISTS workspace.ecomsphere_bronze.orders_appended")
```

2. Run **Cell 06**. It appends the orders with the two metadata columns.

**Cell 06 · Append orders with metadata**

```python
from pyspark.sql import functions as F

(spark.read
    .option("header", True)
    .schema("order_id STRING, order_line STRING, order_ts STRING, customer_id STRING, product_id STRING, quantity STRING, unit_price STRING, status STRING")
    .csv("/Volumes/workspace/ecomsphere_raw/source_files/orders")
    .select("*",
            F.current_timestamp().alias("_ingest_ts"),
            F.col("_metadata.file_path").alias("_source_file"))
    .write.mode("append")
    .saveAsTable("workspace.ecomsphere_bronze.orders_appended"))
```

3. Run **Cell 06** again. This is the rerun.
4. Run **Cell 07**. It counts the rows for each load time.

**Cell 07 · Count the appended rows**

```sql
SELECT _ingest_ts, COUNT(*) AS rows
FROM workspace.ecomsphere_bronze.orders_appended
GROUP BY _ingest_ts
ORDER BY _ingest_ts;
```

**Expected:** two load times with 1,030 rows each, 2,060 in total. You can now trace a row, but a rerun still duplicates the file.

### Step 4 — Approach 3: load each file once with COPY INTO

**Work in** · Notebook · **Cells 08–12**

`COPY INTO` is a SQL command that remembers which files it has loaded into a table and skips them. A load that gives the same result when repeated is called **idempotent**. You create the three Bronze tables with their columns, then load them.

1. Run **Cell 08**. It creates the three empty Bronze tables.

**Cell 08 · Create the Bronze tables**

```sql
CREATE TABLE IF NOT EXISTS workspace.ecomsphere_bronze.customers (
  customer_id STRING,
  first_name STRING,
  last_name STRING,
  email STRING,
  city STRING,
  country STRING,
  updated_at STRING,
  _ingest_ts TIMESTAMP,
  _source_file STRING
);

CREATE TABLE IF NOT EXISTS workspace.ecomsphere_bronze.products (
  product_id STRING,
  product_name STRING,
  category STRING,
  unit_price STRING,
  updated_at STRING,
  _ingest_ts TIMESTAMP,
  _source_file STRING
);

CREATE TABLE IF NOT EXISTS workspace.ecomsphere_bronze.orders (
  order_id STRING,
  order_line STRING,
  order_ts STRING,
  customer_id STRING,
  product_id STRING,
  quantity STRING,
  unit_price STRING,
  status STRING,
  _ingest_ts TIMESTAMP,
  _source_file STRING
);
```

2. Run **Cell 09**. It loads customers.

**Cell 09 · Load customers**

```sql
COPY INTO workspace.ecomsphere_bronze.customers
FROM (
  SELECT *,
         current_timestamp() AS _ingest_ts,
         _metadata.file_path AS _source_file
  FROM '/Volumes/workspace/ecomsphere_raw/source_files/customers'
)
FILEFORMAT = CSV
FORMAT_OPTIONS ('header' = 'true');
```

**Expected:** `num_inserted_rows` is 105.

3. Run **Cell 10**. It loads products.

**Cell 10 · Load products**

```sql
COPY INTO workspace.ecomsphere_bronze.products
FROM (
  SELECT *,
         current_timestamp() AS _ingest_ts,
         _metadata.file_path AS _source_file
  FROM '/Volumes/workspace/ecomsphere_raw/source_files/products'
)
FILEFORMAT = CSV
FORMAT_OPTIONS ('header' = 'true');
```

**Expected:** `num_inserted_rows` is 52.

4. Run **Cell 11**. It loads order lines.

**Cell 11 · Load orders**

```sql
COPY INTO workspace.ecomsphere_bronze.orders
FROM (
  SELECT *,
         current_timestamp() AS _ingest_ts,
         _metadata.file_path AS _source_file
  FROM '/Volumes/workspace/ecomsphere_raw/source_files/orders'
)
FILEFORMAT = CSV
FORMAT_OPTIONS ('header' = 'true');
```

**Expected:** `num_inserted_rows` is 1,030.

5. Run **Cell 12**. It counts the three tables.

**Cell 12 · Check the Bronze counts**

```sql
SELECT 'customers' AS table_name, COUNT(*) AS rows, COUNT(_source_file) AS rows_with_source FROM workspace.ecomsphere_bronze.customers
UNION ALL
SELECT 'products', COUNT(*), COUNT(_source_file) FROM workspace.ecomsphere_bronze.products
UNION ALL
SELECT 'orders', COUNT(*), COUNT(_source_file) FROM workspace.ecomsphere_bronze.orders;
```

**Expected:** 105, 52, and 1,030 rows. `rows_with_source` matches `rows`, so every row can be traced to a file.

<details>
<summary><b>Optional: see the bad rows that Bronze kept</b></summary>

Run **Cell 12A** and find the row with an empty `customer_id` and the row with no `@` in `email`.

**Cell 12A · Show two bad customer rows**

```sql
SELECT customer_id, email, _source_file
FROM workspace.ecomsphere_bronze.customers
WHERE customer_id IS NULL OR email NOT LIKE '%@%';
```

**Expected:** 2 rows. Bronze keeps them; you deal with them in Silver.

</details>

### Step 5 — Rerun the load

**Work in** · Notebook · **Cells 13–14**

This is the test that Approach 2 failed. No new file has arrived, so nothing should be added.

1. Run **Cell 13**. It repeats the orders load.

**Cell 13 · Load orders again**

```sql
COPY INTO workspace.ecomsphere_bronze.orders
FROM (
  SELECT *,
         current_timestamp() AS _ingest_ts,
         _metadata.file_path AS _source_file
  FROM '/Volumes/workspace/ecomsphere_raw/source_files/orders'
)
FILEFORMAT = CSV
FORMAT_OPTIONS ('header' = 'true');
```

**Expected:** `num_inserted_rows` is 0.

2. Run **Cell 14**. It counts the orders table.

**Cell 14 · Count orders after the rerun**

```sql
SELECT COUNT(*) AS rows FROM workspace.ecomsphere_bronze.orders;
```

**Expected:** 1,030 rows, so the rerun added nothing.

**Check your result.**

| Load method | Orders after two runs | Traceable to a file |
|---|---:|---|
| Inferred types, overwrite | 1,030 | No |
| Explicit strings, append | 2,060 | Yes |
| `COPY INTO` | 1,030 | Yes |

Overwrite also avoids duplicates, but it replaces what the table held before. `COPY INTO` keeps earlier loads and adds only new files.

The full Bronze load is also saved as a project notebook: [01_ingest_bronze.py](../../../projects/ecomsphere/notebooks/bronze/01_ingest_bronze.py). Keep your tables; the Silver lesson reads them.

<details>
<summary><b>Restart the lab</b></summary>

Run this cell, then start again at Step 2. Dropping a table also clears its `COPY INTO` load history.

**Cell 15 · Drop the tables from this lesson**

```python
for table in ["orders_inferred", "orders_appended", "customers", "products", "orders"]:
    spark.sql(f"DROP TABLE IF EXISTS workspace.ecomsphere_bronze.{table}")
```

</details>

## Go deeper

<details>
<summary><b>When COPY INTO is not enough</b></summary>

`COPY INTO` suits scheduled loads of a modest number of files. For large or continuously growing folders, Databricks recommends Auto Loader or streaming tables. Chapter 08 covers Auto Loader.

`COPY INTO` tracks files, not rows. A file with the same rows under a new name is loaded again, and a changed file with an old name is skipped. Silver removes duplicate rows.

</details>

## Check your understanding

1. Why does Bronze keep `quantity` as a string?
2. What makes a load idempotent?
3. Which two columns let you trace a Bronze row?

## FAQ

<details>
<summary><b>Why not fix the bad rows while loading them?</b></summary>

You would lose what the source sent. With the raw row in Bronze, you can change a cleaning rule and rebuild Silver without asking for the file again.

</details>

<details>
<summary><b>I uploaded a corrected file with the same name. Why is it not loaded?</b></summary>

`COPY INTO` skips a file that it has already loaded, even if the file changed. Upload the correction under a new name.

</details>

## References

- [COPY INTO](https://docs.databricks.com/aws/en/sql/language-manual/delta-copy-into)
- [File metadata column](https://docs.databricks.com/aws/en/ingestion/file-metadata-column)
- [Upload files to a volume](https://docs.databricks.com/aws/en/ingestion/file-upload/upload-to-volume)
- [Serverless compute limitations](https://docs.databricks.com/aws/en/compute/serverless/limitations)
