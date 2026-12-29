# 11.02 — Data layout optimization

**Free Edition**

## Reading every file to find one city

A query asks for one city's orders, but each of the 4 files holds rows of every city, so all 4 files are read to return a quarter of the rows. How do you lay out data so that a query skips the files it does not need?

| Layout | Files that may hold Pune | Files read for Pune |
|---|---:|---:|
| Cities mixed in every file | 4 of 4 | 4 |
| Each city's rows together | 1 of 4 | 1 |

## The big picture

For each file, Delta keeps **statistics** such as the smallest and largest value of a column. A query skips a file whose range can't match its filter. This is **data skipping**. A good layout keeps similar values in the same files.

```mermaid
flowchart LR
    Q["WHERE city = 'Pune'"] --> S{"Could this file hold Pune?"}
    S -->|yes| R["Read it"]
    S -->|no| K["Skip it"]
```

| Technique | How it groups data | Use today |
|---|---|---|
| **Partitioning** | One folder per value | Very large tables with a low-cardinality column |
| **Z-ordering** | Sorts related values together during `OPTIMIZE` | Older tables |
| **Liquid clustering** | Clusters by chosen keys, which you can change later | Recommended for new tables |

**Cardinality** is the number of different values in a column.

Use either Z-ordering or liquid clustering on a table, not both. After you change clustering keys, existing files are rearranged only when they are optimized again. On a table as small as this lab's, expect little difference in speed.

## What you need

- A Databricks Free Edition workspace.
- A new notebook. **Cell 01** creates the data. For a cell marked SQL, switch the cell language to **SQL**.

---

## Exercise

### Step 1 — Approach 1: partition the table

**Work in** · Notebook · **Cells 01–03**

The data is 1 million orders across 4 cities.

1. Run **Cell 01**. It creates the source data.

**Cell 01 · Create 1 million orders**

```python
from pyspark.sql import functions as F

spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.tg117_1102")
cities = F.array(F.lit("Pune"), F.lit("Delhi"), F.lit("Mumbai"), F.lit("Chennai"))

orders = (spark.range(0, 1_000_000)
    .withColumnRenamed("id", "order_id")
    .withColumn("city", F.get(cities, (F.col("order_id") % 4).cast("int")))
    .withColumn("amount", (F.col("order_id") % 5000).cast("int")))
```

2. Run **Cell 02**. It writes a table partitioned by city.

**Cell 02 · Write a partitioned table**

```python
orders.write.mode("overwrite").partitionBy("city").saveAsTable("workspace.tg117_1102.orders_partitioned")
```

3. Run **Cell 03**. It shows the query plan for one city.

**Cell 03 · See partition pruning**

```sql
EXPLAIN SELECT SUM(amount) FROM workspace.tg117_1102.orders_partitioned WHERE city = 'Pune';
```

**Expected:** a plan where the filter on `city` appears as a partition filter. Only the Pune partition is read. This is **partition pruning**.

Partitioning works here because there are 4 cities. Partitioning by `order_id` would make 1 million tiny folders.

### Step 2 — Approach 2: liquid clustering

**Work in** · Notebook · **Cells 04–07**

With clustering you name the columns that queries filter on. There are no folders, and you can change the columns later.

1. Run **Cell 04**. It creates a clustered table.

**Cell 04 · Create a clustered table**

```sql
CREATE OR REPLACE TABLE workspace.tg117_1102.orders_clustered
(order_id BIGINT, city STRING, amount INT)
CLUSTER BY (city, order_id);
```

2. Run **Cell 05**. It loads the data and lets `OPTIMIZE` cluster it.

**Cell 05 · Load and cluster the data**

```python
orders.write.mode("append").saveAsTable("workspace.tg117_1102.orders_clustered")
spark.sql("OPTIMIZE workspace.tg117_1102.orders_clustered")
```

3. Run **Cell 06**. It shows the clustering columns.

**Cell 06 · Show the table layout**

```python
display(spark.sql("DESCRIBE DETAIL workspace.tg117_1102.orders_clustered")
        .select("clusteringColumns", "partitionColumns", "numFiles", "sizeInBytes"))
```

**Expected:** `clusteringColumns` lists `city` and `order_id`, and `partitionColumns` is empty.

4. Run **Cell 07**. It queries one city.

**Cell 07 · Query one city**

```sql
SELECT COUNT(*) AS orders, SUM(amount) AS total
FROM workspace.tg117_1102.orders_clustered
WHERE city = 'Pune';
```

**Expected:** 250,000 orders.

> [!NOTE]
> This table is small and may fit in one file, so there is little to skip. Skipping pays off when a table has many files.

### Step 3 — Change the keys

**Work in** · Notebook · **Cell 08**

Queries now filter on `amount` instead of `city`. With partitioning you would rewrite the whole table and its folders.

1. Run **Cell 08**. It changes the clustering columns.

**Cell 08 · Change the clustering keys**

```sql
ALTER TABLE workspace.tg117_1102.orders_clustered CLUSTER BY (amount);
```

**Expected:** the command succeeds. New data and later `OPTIMIZE` runs use the new key.

<details>
<summary><b>Restart the lab</b></summary>

Run this cell, then start again at Step 1.

**Cell 09 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS workspace.tg117_1102 CASCADE")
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

## Check your understanding

1. What lets a query skip a file?
2. Why is a customer ID a poor partition column?
3. What is one advantage of liquid clustering over partitioning?

## FAQ

<details>
<summary><b>Can a table have both partitions and liquid clustering?</b></summary>

No. Choose one.

</details>

## References

- [Liquid clustering](https://docs.databricks.com/aws/en/delta/clustering)
- [Data skipping](https://docs.databricks.com/aws/en/delta/data-skipping)
- [When to partition](https://docs.databricks.com/aws/en/tables/partitions)
