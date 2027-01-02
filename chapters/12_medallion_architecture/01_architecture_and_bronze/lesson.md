# 12.01 — CedarCart setup and Bronze ingestion

**Free Edition**

## How do three files become a sales dashboard?

**CedarCart** is a fictional online shop. This project starts here. It uses three CSV files and its own schemas, so you can begin with an empty Free Edition workspace.

| Part | What you build | How you check it |
|---|---|---|
| 12.01 · Bronze | A volume and three raw Delta tables | Load the same files twice and compare counts |
| 12.02 · Silver | Clean tables and a place for rejected rows | Account for all 1,030 order lines |
| 12.03 · Gold | Daily totals, a five-task job and a dashboard | Compare sales across tables and charts |

Keep the tables until the end of 12.03. Use the lesson cells for the first build. The [project notebooks](../../../projects/cedarcart/README.md) let you automate that build later.

## Can you rerun yesterday’s load safely?

CedarCart needs daily sales by city and category. Before anyone calculates sales, the team must be able to trace each order line to its file and retry a failed load.

| Same `orders.csv` | First load | Retry with no new file |
|---|---:|---:|
| Append every row | 1,030 | **2,060** |
| `COPY INTO` the same Delta table | 1,030 | **1,030** |

## Build the Bronze layer

A **medallion architecture** gives each layer one job. Bronze preserves what arrived. Silver checks the rows. Gold applies the sales rules.

```mermaid
flowchart TD
    V["Unity Catalog volume · 3 CSV files"] -->|COPY INTO| B["Bronze · 3 Delta tables"]
    B --> S["Silver · validate and remove repeats"]
    S --> G["Gold · daily revenue"]
```

Use a notebook to load each folder in the `source_files` volume into its own table in `cedarcart.cedarcart_bronze`.

| File → Bronze table | Rows | What one source row describes |
|---|---:|---|
| `customers.csv` → `customers` | 105 | One customer version, linked by `customer_id` |
| `products.csv` → `products` | 52 | One product record, linked by `product_id` |
| `orders.csv` → `orders` | 1,030 | One line on an order, including its customer and product |

An order can have several lines. Keep every source value as text, including mistakes. Add the file path and load time so a bad row can be traced later.

## What you need

- A Databricks Free Edition workspace.
- Three files from this repository: [customers.csv](../../../projects/cedarcart/datasets/customers.csv), [products.csv](../../../projects/cedarcart/datasets/products.csv), and [orders.csv](../../../projects/cedarcart/datasets/orders.csv).
- A new notebook. For a cell marked SQL below, switch the cell language to **SQL**.

Free Edition has a daily usage quota. If compute stops, continue after the quota resets.

Create `cedarcart` in Catalog Explorer before running the first cell. Keep this catalog for all three project lessons.

<details>
<summary><b>Create the cedarcart catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `cedarcart` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `cedarcart`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

## Exercise

### Step 1 — Set up the project

**Work in** · Notebook for **Cells 01–03**, upload screen for the files

Each folder feeds one Bronze table. The first two cells match the [project setup notebook](../../../projects/cedarcart/setup/00_setup.py). Use the cells here once.

1. Download the three CSV files. On GitHub, open each file and use **Download raw file**.
2. In the notebook, run **Cell 01 · Create the schemas and the volume**

```python
for schema in ["cedarcart_raw", "cedarcart_bronze", "cedarcart_silver", "cedarcart_gold"]:
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS cedarcart.{schema}")
spark.sql("CREATE VOLUME IF NOT EXISTS cedarcart.cedarcart_raw.source_files")
```

3. Run **Cell 02 · Create one folder for each source**

```python
root = "/Volumes/cedarcart/cedarcart_raw/source_files"
for source in ["customers", "products", "orders"]:
    dbutils.fs.mkdirs(f"{root}/{source}")
```

#### Upload the three files

4. In the left sidebar, click **New**, then **Add or upload data**.
5. Click **Upload files to a volume**.
6. Upload each file to its own folder under `/Volumes/cedarcart/cedarcart_raw/source_files`.

   | File | Destination folder | Expected rows |
   |---|---|---:|
   | `customers.csv` | `customers/` | 105 |
   | `products.csv` | `products/` | 52 |
   | `orders.csv` | `orders/` | 1,030 |

7. In the notebook, run **Cell 03** to check the uploaded files.

**Cell 03 · Check the uploaded files**

```python
for source, expected in [("customers", 105), ("products", 52), ("orders", 1030)]:
    rows = spark.read.option("header", True).csv(f"{root}/{source}").count()
    print(source, rows, "OK" if rows == expected else f"expected {expected}")
```

**Expected:** `customers 105 OK`, `products 52 OK`, and `orders 1030 OK`.

### Step 2 — Let Spark guess the types

**Work in** · Notebook · **Cell 04**

The quick way is to ask Spark to infer the column types and save the result. You start with the 1,030 order lines. Compare the types with what you would expect for a date and a price.

1. Run **Cell 04**. It reads the orders file, saves a practice table, and prints the column types.

**Cell 04 · Load orders with inferred types**

```python
orders = (spark.read
          .option("header", True)
          .option("inferSchema", True)
          .csv("/Volumes/cedarcart/cedarcart_raw/source_files/orders"))

orders.write.mode("overwrite").saveAsTable("cedarcart.cedarcart_bronze.orders_inferred")
orders.printSchema()
```

**Expected:** `order_ts` is a string because some values are not real dates. `unit_price` is a double, which is a poor type for money.

The types depend on whatever the file holds that day. The table also can't tell you which file a row came from or when it arrived.

### Step 3 — Fix the types and add metadata

**Work in** · Notebook · **Cells 05–07**

Bronze keeps every value as a string, so a bad value can't change the schema or stop the load. Two extra columns record the load: `_ingest_ts` is the load time and `_source_file` is the file path. You then run the load twice.

1. Run **Cell 05 · Reset the append practice table**

```python
spark.sql("DROP TABLE IF EXISTS cedarcart.cedarcart_bronze.orders_appended")
```

2. Run **Cell 06 · Append orders with metadata**

```python
from pyspark.sql import functions as F

(spark.read
    .option("header", True)
    .schema("order_id STRING, order_line STRING, order_ts STRING, customer_id STRING, product_id STRING, quantity STRING, unit_price STRING, status STRING")
    .csv("/Volumes/cedarcart/cedarcart_raw/source_files/orders")
    .select("*",
            F.current_timestamp().alias("_ingest_ts"),
            F.col("_metadata.file_path").alias("_source_file"))
    .write.mode("append")
    .saveAsTable("cedarcart.cedarcart_bronze.orders_appended"))
```

3. Run **Cell 06** again with the same file.
4. Run **Cell 07 · Count the appended rows**

```sql
SELECT _ingest_ts, COUNT(*) AS rows
FROM cedarcart.cedarcart_bronze.orders_appended
GROUP BY _ingest_ts
ORDER BY _ingest_ts;
```

**Expected:** two load times with 1,030 rows each, 2,060 in total. You can now trace a row, but a rerun still duplicates the file.

### Step 4 — Load each file once with COPY INTO

**Work in** · Notebook · **Cells 08–12**

`COPY INTO` is a SQL command that remembers which files it has loaded into a table and skips them. A load that gives the same result when repeated is called **idempotent**. You create the three Bronze tables with their columns, then load them.

1. Run **Cell 08 · Create the Bronze tables**

```sql
CREATE TABLE IF NOT EXISTS cedarcart.cedarcart_bronze.customers (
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

CREATE TABLE IF NOT EXISTS cedarcart.cedarcart_bronze.products (
  product_id STRING,
  product_name STRING,
  category STRING,
  unit_price STRING,
  updated_at STRING,
  _ingest_ts TIMESTAMP,
  _source_file STRING
);

CREATE TABLE IF NOT EXISTS cedarcart.cedarcart_bronze.orders (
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

2. Run **Cell 09 · Load customers**

```sql
COPY INTO cedarcart.cedarcart_bronze.customers
FROM (
  SELECT *,
         current_timestamp() AS _ingest_ts,
         _metadata.file_path AS _source_file
  FROM '/Volumes/cedarcart/cedarcart_raw/source_files/customers'
)
FILEFORMAT = CSV
FORMAT_OPTIONS ('header' = 'true');
```

**Expected:** `num_inserted_rows` is 105.

3. Run **Cell 10 · Load products**

```sql
COPY INTO cedarcart.cedarcart_bronze.products
FROM (
  SELECT *,
         current_timestamp() AS _ingest_ts,
         _metadata.file_path AS _source_file
  FROM '/Volumes/cedarcart/cedarcart_raw/source_files/products'
)
FILEFORMAT = CSV
FORMAT_OPTIONS ('header' = 'true');
```

**Expected:** `num_inserted_rows` is 52.

4. Run **Cell 11 · Load orders**

```sql
COPY INTO cedarcart.cedarcart_bronze.orders
FROM (
  SELECT *,
         current_timestamp() AS _ingest_ts,
         _metadata.file_path AS _source_file
  FROM '/Volumes/cedarcart/cedarcart_raw/source_files/orders'
)
FILEFORMAT = CSV
FORMAT_OPTIONS ('header' = 'true');
```

**Expected:** `num_inserted_rows` is 1,030.

5. Run **Cell 12 · Check the Bronze counts**

```sql
SELECT 'customers' AS table_name, COUNT(*) AS rows, COUNT(_source_file) AS rows_with_source FROM cedarcart.cedarcart_bronze.customers
UNION ALL
SELECT 'products', COUNT(*), COUNT(_source_file) FROM cedarcart.cedarcart_bronze.products
UNION ALL
SELECT 'orders', COUNT(*), COUNT(_source_file) FROM cedarcart.cedarcart_bronze.orders;
```

**Expected:** 105, 52, and 1,030 rows. `rows_with_source` matches `rows`, so every row can be traced to a file.

<details>
<summary><b>Optional: see the bad rows that Bronze kept</b></summary>

Run **Cell 12A** and find the row with an empty `customer_id` and the row with no `@` in `email`.

**Cell 12A · Show two bad customer rows**

```sql
SELECT customer_id, email, _source_file
FROM cedarcart.cedarcart_bronze.customers
WHERE customer_id IS NULL OR email NOT LIKE '%@%';
```

**Expected:** 2 rows. Bronze keeps them; you deal with them in Silver.

</details>

### Step 5 — Rerun the load

**Work in** · Notebook · **Cells 13–14**

This is the test that Approach 2 failed. No new file has arrived, so nothing should be added.

1. Run **Cell 13 · Load orders again**

```sql
COPY INTO cedarcart.cedarcart_bronze.orders
FROM (
  SELECT *,
         current_timestamp() AS _ingest_ts,
         _metadata.file_path AS _source_file
  FROM '/Volumes/cedarcart/cedarcart_raw/source_files/orders'
)
FILEFORMAT = CSV
FORMAT_OPTIONS ('header' = 'true');
```

**Expected:** `num_inserted_rows` is 0.

2. Run **Cell 14 · Count orders after the rerun**

```sql
SELECT COUNT(*) AS rows FROM cedarcart.cedarcart_bronze.orders;
```

**Expected:** 1,030 rows, so the rerun added nothing.

**Check your result.**

| Load method | Orders after two runs | Traceable to a file |
|---|---:|---|
| Inferred types, overwrite | 1,030 | No |
| Explicit strings, append | 2,060 | Yes |
| `COPY INTO` | 1,030 | Yes |

Overwrite also avoids duplicates, but it replaces what the table held before. `COPY INTO` keeps earlier loads and adds only new files.

The full Bronze load is also saved as a project notebook: [01_ingest_bronze.py](../../../projects/cedarcart/notebooks/bronze/01_ingest_bronze.py). Keep your tables. The Silver lesson reads them.

<details>
<summary><b>Restart the lab</b></summary>

Run this cell, then start again at Step 2. Dropping a table also clears its `COPY INTO` load history.

**Cell 15 · Drop the tables from this lesson**

```python
for table in ["orders_inferred", "orders_appended", "customers", "products", "orders"]:
    spark.sql(f"DROP TABLE IF EXISTS cedarcart.cedarcart_bronze.{table}")
```

</details>

## Go deeper

<details>
<summary><b>When COPY INTO is not enough</b></summary>

`COPY INTO` suits scheduled loads of a modest number of files. For large or continuously growing folders, Databricks recommends Auto Loader or streaming tables.

`COPY INTO` tracks files, not rows. A file with the same rows under a new name is loaded again, and a changed file with an old name is skipped. Silver removes duplicate rows.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. Why does Bronze keep `quantity` as a string?
2. What makes a load idempotent?
3. Which two columns let you trace a Bronze row?

</details>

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

---

[Course map](../../../README.md) · **Next** · [12.02 — Silver tables and data quality](../02_silver_and_data_quality/lesson.md)
