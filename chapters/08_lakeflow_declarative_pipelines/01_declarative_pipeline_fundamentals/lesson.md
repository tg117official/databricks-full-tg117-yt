# 08.01 — Declarative pipeline fundamentals

**Free Edition**

## What is a declarative pipeline?

A **data pipeline** connects steps that turn raw data into a useful result. For example, one step keeps only positive numbers. The next step adds them up.

```mermaid
flowchart LR
    A["Input<br/>2, −1, 3"] --> B["Keep positive numbers<br/>2, 3"]
    B --> C["Add them<br/>Total = 5"]
    style A fill:#e2edfa,stroke:#37648a,color:#12344b
    style B fill:#d6f1e9,stroke:#20776c,color:#12344b
    style C fill:#fff0cc,stroke:#996819,color:#12344b
```

The total depends on the clean numbers. This link between steps is called a **dependency**.

In a **declarative pipeline**, you describe what each table should contain. Databricks uses those descriptions to work out which table to update first.

The Databricks tool that does this is called **Lakeflow Spark Declarative Pipelines**. You can write the rules in Python or SQL.

## What can go wrong when you run each step yourself?

A **notebook** lets you run code one block at a time. Each block is called a **cell**. Imagine one cell saves the clean numbers in a table and another adds them up.

Now **4** arrives. What happens if you rerun only the cell that calculates the total?

```mermaid
flowchart TD
    A["New input<br/>2, −1, 3, 4"] --> B["Skip the cleaning step"]
    A --> C["Run the cleaning step"]
    B --> D["Read the old table<br/>2, 3"]
    C --> E["Read the updated table<br/>2, 3, 4"]
    D --> F["Old total = 5"]
    E --> G["New total = 9"]
    style F fill:#fce3da,stroke:#b05a3a,color:#7d301a
    style G fill:#d6f1e9,stroke:#20776c,color:#12344b
```

**Both calculations succeed.** The first still shows **5** because the saved table is out of date. Someone has to make sure the cleaning step runs before the total is calculated.

## What do “imperative” and “declarative” mean?

**Imperative** means you give the steps in order. In an ordinary notebook, you might say “Read the numbers, keep the positive ones, save them, then add them up.”

**Declarative** means you describe the results you want. The same calculation needs two definitions.

| Result | What it should contain |
|---|---|
| Clean numbers | All input values greater than zero |
| Total | The sum of the clean numbers |

The definition of the total refers to the clean numbers. Lakeflow finds that link in your code, even if you write the definition for the total first.

### How does Lakeflow use those links?

Suppose you also want a count. Lakeflow builds a **dependency graph**. Each arrow shows which result the next step needs.

```mermaid
flowchart TD
    A["Input numbers"] --> B["Clean numbers<br/>2, 3, 4"]
    B --> C["Sum = 9"]
    B --> D["Count = 3"]
    style B fill:#d6f1e9,stroke:#20776c,color:#12344b
    style C fill:#e2edfa,stroke:#37648a,color:#12344b
    style D fill:#e2edfa,stroke:#37648a,color:#12344b
```

The sum and count both need the clean numbers. Neither needs the other, so they can run in parallel once the clean numbers are ready.

## Which work does Lakeflow handle?

| When you need to… | With separate notebook steps | With a Lakeflow pipeline |
|---|---|---|
| Set the order | Run the cells in order or set up a job to do it | Lakeflow follows the links between tables |
| Save a result | Write code to save each table | Define the result and Lakeflow manages the write |
| Find a failure | Check the cells or task logs to find where work stopped | Inspect the graph and the error for the affected step |
| Recover from a temporary problem | Decide what to rerun or configure retries | Lakeflow can retry temporary failures |

**You still choose the rules.** If the rule says “keep values above 10” when you meant “above 0,” Lakeflow will follow the rule you wrote. You need to correct it.

## How does this look in a notebook and a pipeline?

The example below uses five orders. One amount is negative. Keeping only positive amounts leaves four orders across three cities.

![The notebook runs the filter before the sum. The pipeline lists city_sales first but builds orders_clean first because the totals read the clean rows.](assets/execution-order.svg)

Look for the line that reads `orders_clean` inside the definition of `city_sales`. That line tells Lakeflow which result to prepare first.

Older examples use the name **Delta Live Tables (DLT)**. The Python code below uses `pyspark.pipelines`.

## What you need

- A Databricks Free Edition workspace.
- A new notebook for the imperative version.
- Free Edition allows one active pipeline of each type, so delete this lab pipeline after checking its output and before creating another.

Create `lab_0801` in Catalog Explorer before running the first cell. Reserve `tg117_0801` inside it for this exercise.

<details>
<summary><b>Create the lab_0801 catalog in the web interface</b></summary>

1. Open **Catalog** → **Quick access** → **Catalogs** → **Create catalog**.
2. Choose **Standard**, enter `lab_0801` and check the managed storage setting.
3. Click **Create**. Refresh **Catalog** and open `lab_0801`. Leave the workspace default unchanged.

Use a private practice catalog. If the name already exists, reuse it only for this exercise. You need `CREATE CATALOG` on the metastore or help from an admin. If a storage path is required, ask the admin for a separate managed storage folder.

</details>

## Exercise

### Step 1 — A notebook

**Work in** · Notebook · **Cells 01–03**

You build three tables: 5 raw orders, the valid ones, and a total by city. One order has a negative amount.

1. Run **Cell 01 · Create raw orders**

```python
spark.sql("CREATE SCHEMA IF NOT EXISTS lab_0801.tg117_0801")
spark.createDataFrame(
    [("O1", "Pune", 1500), ("O2", "Delhi", 500), ("O3", "Pune", 9000), ("O4", "Delhi", -100), ("O5", "Mumbai", 2500)],
    "order_id STRING, city STRING, amount INT"
).write.mode("overwrite").saveAsTable("lab_0801.tg117_0801.raw_orders")
```

2. Run **Cell 02 · Build the clean table**

```python
(spark.table("lab_0801.tg117_0801.raw_orders")
    .where("amount > 0")
    .write.mode("overwrite").saveAsTable("lab_0801.tg117_0801.notebook_orders_clean"))
```

3. Run **Cell 03 · Build the city totals**

```python
(spark.table("lab_0801.tg117_0801.notebook_orders_clean")
    .groupBy("city").sum("amount").withColumnRenamed("sum(amount)", "revenue")
    .write.mode("overwrite").saveAsTable("lab_0801.tg117_0801.notebook_city_sales"))
display(spark.table("lab_0801.tg117_0801.notebook_city_sales").orderBy("city"))
```

**Expected:** Delhi 500, Mumbai 2500, Pune 10500. It works only because you ran Cell 02 before Cell 03.

### Step 2 — Create a pipeline

**Work in** · Workspace sidebar and pipeline editor

A pipeline has source files that define tables, and settings that say where to create them.

1. In the left sidebar, click **New**, then **ETL pipeline**.
2. Click the pipeline name at the top and type `tg117_0801_pipeline`.
3. Click the catalog and schema next to the name, and set:

   | Field | Value |
   |---|---|
   | **Default catalog** | `lab_0801` |
   | **Default schema** | `tg117_0801` |

4. If the editor asks how to start, choose to start with an empty Python file.

### Step 3 — Define the tables

**Work in** · Pipeline source file · **Cell 04**

Each function returns a DataFrame, and the decorator above it says what kind of table it becomes. A **materialized view** stores the result of a query. The code lists `city_sales` first, on purpose. Predict which table is built first.

1. Paste **Cell 04** into the Python source file.

**Cell 04 · Define the pipeline**

```python
from pyspark import pipelines as dp
from pyspark.sql import functions as F

@dp.materialized_view
def city_sales():
    return spark.read.table("orders_clean").groupBy("city").agg(F.sum("amount").alias("revenue"))

@dp.materialized_view
def orders_clean():
    return spark.read.table("raw_orders").where("amount > 0")
```

2. Click **Dry run**.

**Expected:** the run succeeds, and the graph shows `orders_clean` before `city_sales`. A dry run checks the definitions and writes no data.

3. Click **Run pipeline**.

**Expected:** both tables finish. `orders_clean` has 4 rows and `city_sales` has 3.

4. In a new notebook cell, run **Cell 05**. It reads the result.

**Cell 05 · Read the pipeline result**

```python
display(spark.table("lab_0801.tg117_0801.city_sales").orderBy("city"))
```

**Expected:** the three city totals match the notebook.

| Result to compare | Notebook | Pipeline |
|---|---:|---:|
| Delhi | 500 | 500 |
| Mumbai | 2,500 | 2,500 |
| Pune | 10,500 | 10,500 |

Both exclude `O4`. The difference is who works out the order of execution.

<details>
<summary><b>Restart the lab</b></summary>

1. In **Jobs & Pipelines**, delete `tg117_0801_pipeline`.
2. Run this cell.

**Cell 06 · Drop the lab schema**

```python
spark.sql("DROP SCHEMA IF EXISTS lab_0801.tg117_0801 CASCADE")
```

</details>

## Go deeper

<details>
<summary><b>Where the dependency comes from</b></summary>

`spark.read.table("orders_clean")` names a dataset that the same pipeline defines. Lakeflow may read the definitions more than once while planning an update. Each function should return a DataFrame, which describes the rows you want. Leave actions such as `count()` and saving a table with `write` outside these functions.

</details>

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. Why did the pipeline build `orders_clean` first?
2. What does a dry run do?
3. What does a materialized view store?

</details>

<details>
<summary><b>Do I have to choose between notebooks and pipelines?</b></summary>

No. A notebook is useful for exploring data one step at a time. A pipeline is useful for keeping related tables up to date. **Lakeflow Jobs** can schedule a pipeline update and run a notebook as another task. The pipeline uses its own compute.

</details>

## References

- [Lakeflow Spark Declarative Pipelines](https://docs.databricks.com/aws/en/ldp/)
- [Pipeline concepts](https://docs.databricks.com/aws/en/ldp/concepts) · [Pipeline updates](https://docs.databricks.com/aws/en/ldp/updates)
- [Python reference](https://docs.databricks.com/aws/en/ldp/developer/python-ref)
- [Pipeline editor](https://docs.databricks.com/aws/en/ldp/multi-file-editor)

---

[Course map](../../../README.md) · **Next** · [08.02 — Building declarative pipelines](../02_building_declarative_pipelines/lesson.md)
