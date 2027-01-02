# 10.02 — Data layout optimization

**Free Edition**

## Read fewer files for the same answer

A table has a million orders. You want the 250,000 orders from Pune. If every file mixes several cities, Databricks may have to open every file to find those rows. Reading all the data is a **full scan**.

**Data layout** means how rows are grouped into files. A good layout helps Databricks rule out files before it opens them.

```mermaid
flowchart TD
    Q["Find Pune orders"] --> A["Mixed cities"]
    Q --> B["Cities grouped together"]
    A --> C["Delhi, Pune<br/>Read"]
    A --> D["Mumbai, Pune<br/>Read"]
    B --> E["Delhi, Mumbai<br/>Skip"]
    B --> F["Pune<br/>Read"]
    style C fill:#dceefa,stroke:#37648a,color:#12344b
    style D fill:#dceefa,stroke:#37648a,color:#12344b
    style E fill:#f2f3f5,stroke:#737982,color:#424950
    style F fill:#d6f1e9,stroke:#20776c,color:#12344b
```

### How can Databricks tell?

Delta saves **file statistics** such as the lowest and highest values for a column. If a value falls outside that range, Databricks can skip the file. This is **data skipping**.

| File | First city alphabetically | Last city | Could it contain Pune? |
|---|---|---|---|
| A | Chennai | Mumbai | No. Skip it. |
| B | Delhi | Surat | Maybe. Read it. |
| C | Pune | Pune | Yes. Read it. |

File B might contain only Delhi and Surat. The range tells us what we can rule out.

## Four ways to arrange the rows

| Layout | Where related rows go | When to consider it |
|---|---|---|
| No chosen layout | A file can mix many values | Start here for a small table |
| Partitioning | Separate groups of files for each partition value | An existing large table with a few large partitions |
| Z-Ordering | `OPTIMIZE` brings similar values closer together | An existing Delta table without liquid clustering |
| Liquid clustering | Databricks groups rows using keys you can change | A new table that needs clustering |

Imagine you often look up **device 7**. Here is one possible layout for the same four readings.

| Layout | First group | Second group |
|---|---|---|
| Mixed files | File A · 7, 8 | File B · 8, 7 |
| Partition by device | Folder 7 · 7, 7 | Folder 8 · 8, 8 |
| Z-Order by device | File A · 7, 7 | File B · 8, 8 |
| Liquid clustering by device | File A · 7, 7 | File B · 8, 8 |

The last two can look similar. With Z-Ordering you choose the columns when you run `OPTIMIZE`. Liquid clustering keeps the keys on the table. Neither promises one file per value.

A small table may fit in one file. The next exercises show how to set up and inspect each layout.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

Create `lab_1002` in Catalog Explorer before running the first cell. Reserve `tg117_1002` inside it for this exercise.

<details>
<summary><b>Create the lab_1002 catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_1002` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_1002`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

## Exercise

### Step 1 — Partition the table

**Work in** · Notebook · **Cells 01–03**

**Partitioning** gives each city its own group of files. The query can ignore the other groups when it filters on city. This is **partition pruning**.

```mermaid
flowchart TD
    T["One million orders"] --> P["Pune · read"]
    T --> D["Delhi · skip"]
    T --> M["Mumbai · skip"]
    T --> C["Chennai · skip"]
    style P fill:#d6f1e9,stroke:#20776c,color:#12344b
```

**Cardinality** means the number of different values. Here `city` has four. Each city gets every fourth order, so each partition holds 250,000 rows. A unique `order_id` would create a million tiny partitions.

1. Run **Cell 01 · Create 1 million orders**

```python
from pyspark.sql import functions as F

spark.sql("CREATE SCHEMA IF NOT EXISTS lab_1002.tg117_1002")
cities = F.array(F.lit("Pune"), F.lit("Delhi"), F.lit("Mumbai"), F.lit("Chennai"))

orders = (spark.range(0, 1_000_000)
    .withColumnRenamed("id", "order_id")
    .withColumn("city", F.get(cities, (F.col("order_id") % 4).cast("int")))
    .withColumn("amount", (F.col("order_id") % 5000).cast("int")))
```

2. Run **Cell 02 · Write a partitioned table**

```python
orders.write.mode("overwrite").partitionBy("city").saveAsTable("lab_1002.tg117_1002.orders_partitioned")
```

3. Run **Cell 03 · See partition pruning**

```sql
EXPLAIN SELECT SUM(amount) FROM lab_1002.tg117_1002.orders_partitioned WHERE city = 'Pune';
```

Look for `city` under the partition filters in the plan. `EXPLAIN` shows how Databricks plans to limit the scan to Pune. It does not run the query.

Four cities make pruning easy to see. In practice, table size matters too. Databricks advises against partitioning tables under 1 TB. If you use partitions, aim for at least 1 GB of data in each.

### Step 2 — Try Z-Ordering on its own table

**Work in** · SQL cells in a notebook · **Cells 03A–03C**

A device sends one reading per round. The rows arrive in order of reading number, so readings for device 7 are spread through the data. **Z-Ordering** places rows with similar values close together when it rewrites files. File statistics can then help queries skip unrelated files.

```mermaid
flowchart TD
    Q["Find device 7"] --> A["Mixed files<br/>Both ranges include 7"]
    Q --> B["Possible layout after Z-Ordering"]
    B --> C["Devices 0 to 499<br/>Read"]
    B --> D["Devices 500 to 999<br/>Skip"]
    style C fill:#d6f1e9,stroke:#20776c,color:#12344b
    style D fill:#f2f3f5,stroke:#737982,color:#424950
```

You can run this example on its own after creating `lab_1002`. It makes 20,000 readings for 1,000 devices. Each device occurs 20 times.

**Cell 03A · Create a plain Delta table**

```sql
CREATE SCHEMA IF NOT EXISTS lab_1002.tg117_1002;

CREATE OR REPLACE TABLE lab_1002.tg117_1002.readings_zorder
USING DELTA AS
SELECT id AS reading_id, id % 1000 AS device_id
FROM range(20000);
```

**Cell 03B · Count the readings for device 7**

```sql
SELECT COUNT(*) AS readings
FROM lab_1002.tg117_1002.readings_zorder
WHERE device_id = 7;
```

You should get **20**. The first two reading IDs are 7 and 1,007.

**Cell 03C · Group the rows by device ID**

```sql
OPTIMIZE lab_1002.tg117_1002.readings_zorder ZORDER BY (device_id);
```

Inspect the operation result. Run **Cell 03B** again. You should still see **20**. The picture shows a possible layout on a larger table. A single file cannot demonstrate file skipping.

Choose columns that you filter on often and that have file statistics. Specify them each time you run Z-Ordering. Adding too many columns can make each one less useful.

### Step 3 — Use liquid clustering

**Work in** · Notebook · **Cells 04–07**

Use the `orders` DataFrame from Cell 01. **Liquid clustering** saves the key names on the table. Databricks can use them when it writes or reorganizes data. You can change the keys as your queries change.

```mermaid
flowchart LR
    A["Set keys"] --> B["Write orders"]
    B --> C["OPTIMIZE"]
    C --> D["Check keys"]
```

This is a separate table. Liquid clustering cannot be combined with partitioning or Z-Ordering on the same table.

1. Run **Cell 04 · Create a clustered table**

```sql
CREATE OR REPLACE TABLE lab_1002.tg117_1002.orders_clustered
(order_id BIGINT, city STRING, amount INT)
CLUSTER BY (city, order_id);
```

2. Run **Cell 05**. It loads the data and lets `OPTIMIZE` cluster it.

**Cell 05 · Load and cluster the data**

```python
orders.write.mode("append").saveAsTable("lab_1002.tg117_1002.orders_clustered")
spark.sql("OPTIMIZE lab_1002.tg117_1002.orders_clustered")
```

3. Run **Cell 06 · Show the table layout**

```python
display(spark.sql("DESCRIBE DETAIL lab_1002.tg117_1002.orders_clustered")
        .select("clusteringColumns", "partitionColumns", "numFiles", "sizeInBytes"))
```

**Expected** · `clusteringColumns` lists `city` and `order_id`, and `partitionColumns` is empty.

4. Run **Cell 07 · Query one city**

```sql
SELECT COUNT(*) AS orders, SUM(amount) AS total
FROM lab_1002.tg117_1002.orders_clustered
WHERE city = 'Pune';
```

**Expected** · 250,000 orders and a total of 624,500,000. The Pune amounts run from 0 to 4,996 in steps of 4, then repeat.

> [!NOTE]
> This table is small and may fit in one file, so there is little to skip. Skipping pays off when a table has many files.

### Step 4 — Change the keys

**Work in** · Notebook · **Cell 08**

Queries now filter on `amount` instead of `city`. Changing the partition column would require rewriting the table. With liquid clustering you can change the key in the table definition.

1. Run **Cell 08 · Change the clustering keys**

```sql
ALTER TABLE lab_1002.tg117_1002.orders_clustered CLUSTER BY (amount);
```

Run **Cell 06** again. Look for `amount` as the clustering key. Changing the key does not instantly move the existing rows. Future writes and optimization can use the new key.

## Who chooses the keys?

```mermaid
flowchart TD
    A["Liquid clustering"] --> B["Manual · CLUSTER BY"]
    B --> C["You choose columns<br/>from frequent filters"]
    A --> D["Automatic · CLUSTER BY AUTO"]
    D --> E["Databricks studies queries<br/>and chooses useful keys"]
```

**Automatic liquid clustering** requires predictive optimization on a supported Unity Catalog managed table. It can change keys over time or leave a small table without keys if clustering would add little value.

| Decision | Partitioning | Z-Ordering | Liquid clustering |
|---|---|---|---|
| How do I change the layout? | Rewrite with new partitions | Name columns at the next Z-Order run | Alter the keys or use automatic selection |
| What if a column has many values? | Risk of tiny partitions | Can help selective filters | Can group related values |
| What should I inspect? | Partition filters | File ranges and files read | Clustering keys and files read |

<details>
<summary><b>Restart the lab</b></summary>

This drops the practice schema, including the separate Z-Ordering table. Check that it contains only this lab before you run the cell.

**Cell 09 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS lab_1002.tg117_1002 CASCADE")
```

</details>

**Remember** · Partition pruning rules out entire partitions. Data skipping uses file statistics to rule out individual files.

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. What lets a query skip a file?
2. Why would a unique order ID make a poor partition column?
3. What is one advantage of liquid clustering over partitioning?

</details>

<details>
<summary><b>Can a table have both partitions and liquid clustering?</b></summary>

No. Choose one.

</details>

## References

- [OPTIMIZE and Z-Ordering](https://docs.databricks.com/aws/en/tables/operations/optimize)
- [Clustering keys](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-cluster-by)
- [Liquid clustering](https://docs.databricks.com/aws/en/delta/clustering)
- [Data skipping](https://docs.databricks.com/aws/en/delta/data-skipping)
- [When to partition](https://docs.databricks.com/aws/en/tables/partitions)

---

[Course map](../../../README.md) · **Next** · [10.03 — Compute and query optimization](../03_compute_and_query_optimization/lesson.md)
