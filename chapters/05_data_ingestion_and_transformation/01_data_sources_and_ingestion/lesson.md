# 05.01 — Data sources and ingestion

**Free Edition**

## What is data ingestion?

Your data starts somewhere else, such as a database, a website’s API or a folder of files. **Ingestion** is the work of bringing it into Databricks.

Two questions shape how you do it. The **source** tells you where to connect, and the **format** tells Spark how to read what arrives.

| If your data comes from… | You receive | Start with |
|---|---|---|
| A relational database | Rows, such as customers | Lakeflow Connect or a JDBC read |
| A REST API | Responses, often JSON | Call the API and save the responses |
| A one-time upload | CSV, JSON or Parquet files | Upload to a Unity Catalog volume |
| A cloud storage folder | New files over time | `COPY INTO` or Auto Loader |
| An event stream such as Kafka | Individual events | Structured Streaming |

**Lakeflow Connect** offers ready-made connectors for databases and business applications. You set up the connection. In this lab Spark reads sample files from a volume.

## How can two records become three rows?

A CSV usually has one record per line. A JSON record can hold a list. Here two orders contain three item lines between them.

```mermaid
flowchart TD
    A["O1 · Pune"] --> B["P1 · qty 1"]
    A --> C["P2 · qty 2"]
    D["O2 · Delhi"] --> E["P3 · qty 1"]
```

The function `explode` turns each item in a list into its own row. So **2 order records become 3 rows**. A quantity of two still fits on one line.

What one row stands for is called the **grain**. It changes here from one order to one item in an order.

| Term | Meaning |
|---|---|
| Batch load | Process a set of data at one point in time |
| Incremental load | Process only new or changed data |
| Direct load | Write straight to a table |
| Staged load | Keep the raw files first, so you can load them again |

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the sample files.

This lesson reads files. It does not connect to an outside database or API.

Create `lab_0501` in Catalog Explorer before running the first cell. Reserve `tg117_0501` inside it for this exercise.

<details>
<summary><b>Create the lab_0501 catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_0501` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_0501`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

## Exercise

### Step 1 — Create a CSV and a JSON file

**Work in** · Notebook · **Cell 01**, then Catalog Explorer

The CSV holds 3 products. The JSON file holds 2 orders, one on each line, and each order has a list of items.

1. Run **Cell 01 · Write the sample files**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS lab_0501.tg117_0501")
spark.sql("CREATE VOLUME IF NOT EXISTS lab_0501.tg117_0501.landing")
root = "/Volumes/lab_0501/tg117_0501/landing"

dbutils.fs.put(f"{root}/products.csv",
    "product_id,product_name,price\nP1,Keyboard,1500\nP2,Mouse,500\nP3,\"Monitor, 24 inch\",9000\n", True)

dbutils.fs.put(f"{root}/orders.json",
    '{"order_id":"O1","customer":{"id":"C1","city":"Pune"},"items":[{"product_id":"P1","qty":1},{"product_id":"P2","qty":2}]}\n'
    '{"order_id":"O2","customer":{"id":"C2","city":"Delhi"},"items":[{"product_id":"P3","qty":1}]}\n', True)
```

2. In the left sidebar, click **Catalog**, and open `lab_0501`, `tg117_0501`, **Volumes**, `landing`.

**Expected:** `products.csv` and `orders.json`.

> [!TIP]
> To upload your own file, click **New**, then **Add or upload data**, then **Upload files to a volume**.

### Step 2 — Read with no options

**Work in** · Notebook · **Cell 02**

A CSV reader does not assume that the first line is a header.

1. Run **Cell 02 · Read CSV with defaults**

```python
raw = spark.read.csv(f"{root}/products.csv")
display(raw)
```

**Expected:** 4 rows with columns `_c0`, `_c1`, `_c2`. The header line became data.

### Step 3 — Tell the reader what the file is

**Work in** · Notebook · **Cells 03–05**

You name the header and the types. The third product name contains a comma inside quotes, so check that it stays in one column.

1. Run **Cell 03 · Read CSV with a schema**

```python
products = (spark.read
    .option("header", True)
    .schema("product_id STRING, product_name STRING, price INT")
    .csv(f"{root}/products.csv"))
display(products)
```

**Expected:** 3 rows, and `Monitor, 24 inch` in `product_name`.

2. Run **Cell 04 · Read JSON**

```python
orders = spark.read.json(f"{root}/orders.json")
orders.printSchema()
print(orders.count())
```

**Expected:** 2 rows. `customer` is a **struct**, a value with named fields, and `items` is an **array**, a list.

3. Run **Cell 05 · Flatten the items**

```python
from pyspark.sql import functions as F

lines = (orders
    .select("order_id", F.col("customer.city").alias("city"), F.explode("items").alias("item"))
    .select("order_id", "city", "item.product_id", "item.qty"))
display(lines)
```

**Expected:** 3 rows. `O1` appears twice because it contains two items.

| Order | City | Product | Quantity |
|---|---|---|---:|
| O1 | Pune | P1 | 1 |
| O1 | Pune | P2 | 2 |
| O2 | Delhi | P3 | 1 |

### Step 4 — Save as tables, and compare Parquet

**Work in** · Notebook · **Cells 06–07**

Once loaded, everyone reads tables, not files. **Parquet** stores its own column names and types, so it needs no options.

1. Run **Cell 06 · Save Delta tables**

```python
products.write.mode("overwrite").saveAsTable("lab_0501.tg117_0501.products")
lines.write.mode("overwrite").saveAsTable("lab_0501.tg117_0501.order_lines")
```

2. Run **Cell 07 · Write and read Parquet**

```python
lines.write.mode("overwrite").parquet(f"{root}/order_lines_parquet")
spark.read.parquet(f"{root}/order_lines_parquet").printSchema()
```

**Expected:** 4 columns, with `qty` as a number, without any reader option.

**Check your result.**

| Format | Types stored in the file | Nested data | Readable by eye |
|---|---|---|---|
| CSV | No | No | Yes |
| JSON | Partly | Yes | Yes |
| Parquet | Yes | Yes | No |

<details>
<summary><b>Restart the lab</b></summary>

Run this cell, then start again at Step 1.

**Cell 08 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS lab_0501.tg117_0501 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>Databases and APIs in code</b></summary>

A JDBC read pulls a database table into a DataFrame. It needs network access to the database, and the password belongs in a secret, not in the notebook.

```text
df = (spark.read.format("jdbc")
      .option("url", "jdbc:mysql://<host>:3306/<database>")
      .option("dbtable", "orders")
      .option("user", "<user>")
      .option("password", dbutils.secrets.get("<scope>", "<key>"))
      .load())
```

For an API, save each raw response as a file first. You can then reload it without calling the API again.

Free Edition limits outbound internet access to trusted domains, and does not support Lakeflow Connect database CDC connectors.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. Why did the header become a row in Step 2?
2. How many rows does `explode` give for an order with 3 items?
3. Which source would you bring in with Lakeflow Connect?

</details>

<details>
<summary><b>My JSON file is one large array. Why does the read fail?</b></summary>

The reader expects one object on each line. Add `.option("multiLine", True)` for a file that spreads an object or array over lines.

</details>

## References

- [Lakeflow Connect](https://docs.databricks.com/aws/en/ingestion/)
- [Read JSON files](https://docs.databricks.com/aws/en/query/formats/json)
- [Read CSV files](https://docs.databricks.com/aws/en/query/formats/csv)

---

[Course map](../../../README.md) · **Next** · [05.02 — Spark read and write](../02_spark_read_and_write/lesson.md)
