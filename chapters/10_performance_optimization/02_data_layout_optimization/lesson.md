# 10.02 — Data layout optimization

**Free Edition**

## Can a query skip files before it reads them?

A filter selects **250,000** Pune rows from a million rows. When every file mixes all four cities, the engine may still need to check every file.

Delta can use a column’s smallest and largest values in each file to rule out files. This is **data skipping**.

## Test the filter `city = 'Pune'`

This four-file example illustrates the decision. The lab table may fit in a single file.

| File | Minimum city | Maximum city | Could it contain Pune? |
|---|---|---|---|
| A | Chennai | Chennai | Skip |
| B | Delhi | Delhi | Skip |
| C | Mumbai | Mumbai | Skip |
| D | Pune | Pune | **Read** |

If every file ranged from Chennai to Pune, all four would be candidates. A range can rule out a value even when it cannot prove that value exists.

## How partition pruning differs

Partition pruning uses a partition value to exclude whole folders before opening the files.

```mermaid
flowchart TD
    T["orders_partitioned"] --> P["Pune · read"]
    T --> D["Delhi · skip"]
    T --> C["Chennai · skip"]
    T --> M["Mumbai · skip"]
```

| Technique | Layout | In this lab |
|---|---|---|
| Partitioning | One folder per value. Best for large tables with few distinct values. | Inspect the partition filter |
| Liquid clustering | Group related rows by keys you can change. Recommended for new tables. | Build a second table and change its keys |
| Z-ordering | Bring related values together during `OPTIMIZE` on a table without liquid clustering | Example only |

**Cardinality** is the number of distinct values. Liquid clustering replaces partitioning and Z-ordering on that table. Changing keys affects future writes and optimization. It does not instantly reorganize every old file.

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

The data is 1 million orders across 4 cities.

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

**Expected:** a plan where the filter on `city` appears as a partition filter. Only the Pune partition is read. This is **partition pruning**.

Partitioning works here because there are 4 cities. Partitioning by `order_id` would make 1 million tiny folders.

### Step 2 — Liquid clustering

**Work in** · Notebook · **Cells 04–07**

With clustering you name the columns that queries filter on. There are no folders, and you can change the columns later.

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

**Expected:** `clusteringColumns` lists `city` and `order_id`, and `partitionColumns` is empty.

4. Run **Cell 07 · Query one city**

```sql
SELECT COUNT(*) AS orders, SUM(amount) AS total
FROM lab_1002.tg117_1002.orders_clustered
WHERE city = 'Pune';
```

**Expected:** 250,000 orders.

> [!NOTE]
> This table is small and may fit in one file, so there is little to skip. Skipping pays off when a table has many files.

### Step 3 — Change the keys

**Work in** · Notebook · **Cell 08**

Queries now filter on `amount` instead of `city`. With partitioning you would rewrite the whole table and its folders.

1. Run **Cell 08 · Change the clustering keys**

```sql
ALTER TABLE lab_1002.tg117_1002.orders_clustered CLUSTER BY (amount);
```

**Expected:** the command succeeds. New data and later `OPTIMIZE` runs use the new key.

<details>
<summary><b>Restart the lab</b></summary>

Run this cell, then start again at Step 1.

**Cell 09 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS lab_1002.tg117_1002 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>Z-ordering</b></summary>

```text
OPTIMIZE <table> ZORDER BY (city, order_id);
```

Z-ordering applies to tables without liquid clustering. You must name the columns on each run.

</details>

<details>
<summary><b>Let Databricks choose the keys</b></summary>

`CLUSTER BY AUTO` lets predictive optimization pick and change clustering columns from the queries that run against a managed table.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. What lets a query skip a file?
2. Why is a customer ID a poor partition column?
3. What is one advantage of liquid clustering over partitioning?

</details>

<details>
<summary><b>Can a table have both partitions and liquid clustering?</b></summary>

No. Choose one.

</details>

## References

- [Liquid clustering](https://docs.databricks.com/aws/en/delta/clustering)
- [Data skipping](https://docs.databricks.com/aws/en/delta/data-skipping)
- [When to partition](https://docs.databricks.com/aws/en/tables/partitions)

---

[Course map](../../../README.md) · **Next** · [10.03 — Compute and query optimization](../03_compute_and_query_optimization/lesson.md)
