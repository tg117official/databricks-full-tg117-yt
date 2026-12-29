# 05.01 — Data sources and ingestion

**Free Edition**

## Four sources, four different shapes

EcomSphere gets customers from a database, products as CSV, orders as JSON from an app, and history as Parquet. One CSV reader can't handle them: a JSON file with 2 orders holds 3 items inside. How do you bring each source in the right way?

| Source | Orders in the file | Item lines inside |
|---|---:|---:|
| App orders, JSON | 2 | 3 |

## The big picture

**Ingestion** means bringing data from a source into the platform. The method depends on where the data is and how it arrives.

| Source | Typical way in |
|---|---|
| Relational database (RDBMS) | Lakeflow Connect, or a JDBC read |
| REST API | Code that calls the API and saves the responses as files |
| Files you upload once | Upload to a volume |
| Files that keep arriving in cloud storage | Auto Loader or `COPY INTO` |
| Event stream, such as Kafka | Structured Streaming |

```mermaid
flowchart LR
    DB["Database"] --> L["Delta tables"]
    API["API"] --> F["Files in a volume"] --> L
    Files["CSV, JSON, Parquet"] --> F
```

**Lakeflow Connect** is Databricks' set of built-in connectors for databases and business applications. It is configured rather than coded.

A **batch** load brings in what is there at one time. An **incremental** load brings in only what is new since the last load. A **direct** load reads the source into a table. A **staged** load saves the raw files first, so you can reload without asking the source again.

A source system, such as a database, is not the same as a file format, such as CSV or JSON.

When you turn a list of items into rows, the grain changes: one row per order becomes one row per order line.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the sample files.

This lesson reads files. It does not connect to an outside database or API.

---

## Exercise

### Step 1 — Create a CSV and a JSON file

**Work in** · Notebook · **Cell 01**, then Catalog Explorer

The CSV holds 3 products. The JSON file holds 2 orders, one on each line, and each order has a list of items.

1. Run **Cell 01**. It creates the volume and writes both files.

**Cell 01 · Write the sample files**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.tg117_0501")
spark.sql("CREATE VOLUME IF NOT EXISTS workspace.tg117_0501.landing")
root = "/Volumes/workspace/tg117_0501/landing"

dbutils.fs.put(f"{root}/products.csv",
    "product_id,product_name,price\nP1,Keyboard,1500\nP2,Mouse,500\nP3,\"Monitor, 24 inch\",9000\n", True)

dbutils.fs.put(f"{root}/orders.json",
    '{"order_id":"O1","customer":{"id":"C1","city":"Pune"},"items":[{"product_id":"P1","qty":1},{"product_id":"P2","qty":2}]}\n'
    '{"order_id":"O2","customer":{"id":"C2","city":"Delhi"},"items":[{"product_id":"P3","qty":1}]}\n', True)
```

2. In the left sidebar, click **Catalog**, and open `workspace`, `tg117_0501`, **Volumes**, `landing`.

**Expected:** `products.csv` and `orders.json`.

> [!TIP]
> To upload your own file, click **New**, then **Add or upload data**, then **Upload files to a volume**.

### Step 2 — Approach 1: read with no options

**Work in** · Notebook · **Cell 02**

A CSV reader does not assume that the first line is a header.

1. Run **Cell 02**. It reads the CSV with no options.

**Cell 02 · Read CSV with defaults**

```python
raw = spark.read.csv(f"{root}/products.csv")
display(raw)
```

**Expected:** 4 rows with columns `_c0`, `_c1`, `_c2`. The header line became data.

### Step 3 — Approach 2: tell the reader what the file is

**Work in** · Notebook · **Cells 03–05**

You name the header and the types. The third product name contains a comma inside quotes, so check that it stays in one column.

1. Run **Cell 03**. It reads the CSV with a header and a schema.

**Cell 03 · Read CSV with a schema**

```python
products = (spark.read
    .option("header", True)
    .schema("product_id STRING, product_name STRING, price INT")
    .csv(f"{root}/products.csv"))
display(products)
```

**Expected:** 3 rows, and `Monitor, 24 inch` in `product_name`.

2. Run **Cell 04**. It reads the JSON file and shows the structure.

**Cell 04 · Read JSON**

```python
orders = spark.read.json(f"{root}/orders.json")
orders.printSchema()
print(orders.count())
```

**Expected:** 2 rows. `customer` is a **struct**, a value with named fields, and `items` is an **array**, a list.

3. Run **Cell 05**. It makes one row for each item.

**Cell 05 · Flatten the items**

```python
from pyspark.sql import functions as F

lines = (orders
    .select("order_id", F.col("customer.city").alias("city"), F.explode("items").alias("item"))
    .select("order_id", "city", "item.product_id", "item.qty"))
display(lines)
```

**Expected:** 3 rows. `O1` appears twice, once for each of its items. `explode` turns each list element into a row.

### Step 4 — Save as tables, and compare Parquet

**Work in** · Notebook · **Cells 06–07**

Once loaded, everyone reads tables, not files. **Parquet** stores its own column names and types, so it needs no options.

1. Run **Cell 06**. It saves both tables.

**Cell 06 · Save Delta tables**

```python
products.write.mode("overwrite").saveAsTable("workspace.tg117_0501.products")
lines.write.mode("overwrite").saveAsTable("workspace.tg117_0501.order_lines")
```

2. Run **Cell 07**. It writes Parquet and reads it back.

**Cell 07 · Write and read Parquet**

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
spark.sql("DROP SCHEMA IF EXISTS workspace.tg117_0501 CASCADE")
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

## Check your understanding

1. Why did the header become a row in Step 2?
2. How many rows does `explode` give for an order with 3 items?
3. Which source would you bring in with Lakeflow Connect?

## FAQ

<details>
<summary><b>My JSON file is one large array. Why does the read fail?</b></summary>

The reader expects one object on each line. Add `.option("multiLine", True)` for a file that spreads an object or array over lines.

</details>

## References

- [Lakeflow Connect](https://docs.databricks.com/aws/en/ingestion/)
- [Read JSON files](https://docs.databricks.com/aws/en/query/formats/json)
- [Read CSV files](https://docs.databricks.com/aws/en/query/formats/csv)
