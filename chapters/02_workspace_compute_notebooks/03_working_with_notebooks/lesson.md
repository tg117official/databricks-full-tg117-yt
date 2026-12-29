# 02.03 — Working with notebooks

**Free Edition**

## Five copies of one notebook

A team copies a sales notebook for each of 5 cities and edits the city name in each copy. A fix must then be made 5 times, and one copy is always missed. How do you run one notebook for any city?

| Approach | Notebooks to fix after a bug |
|---|---:|
| One copy for each city | 5 |
| One notebook with a parameter | 1 |

## The big picture

A **widget** is an input box at the top of a notebook. Its value is a **parameter** that the code reads. A job can set the same parameter.

```mermaid
flowchart LR
    W["Widget: city"] --> N["One notebook"] --> R["Result for that city"]
    J["Job parameter"] --> N
```

| Term | Meaning |
|---|---|
| **Spark session** (`spark`) | The entry point to Spark, already created in a notebook |
| **Magic command** | A first line such as `%sql` that changes what a cell does |
| `display` | Shows a result as a table that you can sort and chart |

A **notebook** is a document made of **cells**. It has one default language, and a cell can use another. Variables and temporary views live in your **session**, which ends when you detach or the compute stops.

## What you need

- A Databricks Free Edition workspace.
- A new notebook with the default language **Python**, connected to **Serverless**.

---

## Exercise

### Step 1 — Mix Python and SQL

**Work in** · Notebook · **Cells 01–03**

One notebook can use more than one language. A **temporary view** is a named query that lasts for your session, so SQL can read a DataFrame that Python made.

1. Run **Cell 01**. It makes 6 orders and names them as a view.

**Cell 01 · Create orders and a temporary view**

```python
orders = spark.createDataFrame(
    [("O1", "Pune", 1500), ("O2", "Delhi", 500), ("O3", "Pune", 9000),
     ("O4", "Mumbai", 2500), ("O5", "Delhi", 700), ("O6", "Pune", 300)],
    "order_id STRING, city STRING, amount INT")
orders.createOrReplaceTempView("orders_view")
display(orders)
```

**Expected:** 6 rows.

2. In a new cell, paste **Cell 02** with `%sql` as its first line, and run it.

**Cell 02 · Total by city in SQL**

```sql
SELECT city, SUM(amount) AS total
FROM orders_view
GROUP BY city
ORDER BY city;
```

**Expected:** Delhi 1200, Mumbai 2500, Pune 10800.

> [!TIP]
> You can also switch a cell's language with the language menu at the top right of the cell.

3. In a new cell, paste **Cell 03** with `%md` as its first line, and run it.

**Cell 03 · Add a note**

```text
## Sales by city
Totals include every order in this practice data.
```

**Expected:** a formatted heading and sentence. `%md` cells document a notebook.

### Step 2 — Add a parameter

**Work in** · Notebook · **Cells 04–06**

You add a widget named `city`. Its default value is `Pune`, which has 3 orders worth 10,800.

1. Run **Cell 04**. It creates the widget.

**Cell 04 · Create the city widget**

```python
dbutils.widgets.text("city", "Pune", "City")
```

**Expected:** a **City** box at the top of the notebook.

2. Run **Cell 05**. It reads the value and filters the orders.

**Cell 05 · Filter by the parameter**

```python
from pyspark.sql import functions as F

city = dbutils.widgets.get("city")
city_orders = orders.where(F.col("city") == city)
print(city, city_orders.count(), city_orders.agg(F.sum("amount")).first()[0])
```

**Expected:** `Pune 3 10800`.

3. Type `Delhi` in the **City** box.
4. Run **Cell 05** again.

**Expected:** `Delhi 2 1200`. The code did not change.

5. Run **Cell 06**. It uses the parameter in SQL.

**Cell 06 · Use the parameter in SQL**

```python
display(spark.sql(
    "SELECT order_id, amount FROM orders_view WHERE city = :city ORDER BY order_id",
    args={"city": dbutils.widgets.get("city")}))
```

**Expected:** `O2` 500 and `O5` 700.

`:city` is a **parameter marker**. Spark passes the value separately from the SQL text, so a value can't change the query. Don't build SQL by joining strings with user input.

### Step 3 — Handle a wrong value

**Work in** · Notebook · **Cell 07**

A job could pass a city that has no orders, and the notebook would report success with 0 rows. You make it stop instead.

1. Type `Chennai` in the **City** box.
2. Run **Cell 07**.

**Cell 07 · Fail on an unknown city**

```python
city = dbutils.widgets.get("city")
if orders.where(orders.city == city).count() == 0:
    raise ValueError(f"No orders for city: {city}")
print("OK")
```

**Expected:** an error `No orders for city: Chennai`.

**Check your result.**

| City value | Result |
|---|---|
| `Pune` | 3 orders, 10800 |
| `Delhi` | 2 orders, 1200 |
| `Chennai` | Clear error |

<details>
<summary><b>Restart the lab</b></summary>

Run this cell to remove the widget, then start again at Step 1.

**Cell 08 · Remove the widgets**

```python
dbutils.widgets.removeAll()
```

</details>

## Go deeper

<details>
<summary><b>Other magic commands</b></summary>

| Command | Use |
|---|---|
| `%run ./other_notebook` | Run another notebook in the same session, to share functions |
| `%pip install name` | Install a library for this notebook |
| `%fs ls /Volumes/...` | List files |

Put `%pip` cells at the top of a notebook, because installing can restart Python and clear variables.

</details>

## Check your understanding

1. Why can SQL read `orders_view`?
2. What does a widget value's type look like in Python?
3. Why use a parameter marker in SQL?

## FAQ

<details>
<summary><b>Is a temporary view a table?</b></summary>

No. It stores a query, not data, and it disappears when your session ends.

</details>

## References

- [Widgets](https://docs.databricks.com/aws/en/notebooks/widgets)
- [Parameter markers](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-parameter-marker)
- [Develop code in notebooks](https://docs.databricks.com/aws/en/notebooks/notebooks-code)
