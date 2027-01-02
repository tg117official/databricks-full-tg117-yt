# 02.03 — Working with notebooks

**Free Edition**

## How can one notebook accept different inputs?

A **notebook** is a document made of **cells** that you can run one at a time. Suppose yours reports sales for Pune. If `Pune` is typed into the code, you have to edit the code to report on Delhi.

A **parameter** is a named input, so the same code can run for whichever city you choose.

| Term | Meaning | In this lesson |
|---|---|---|
| Cell | One block of code or notes | Each numbered step |
| Parameter | An input you can change without editing code | `city` |
| Widget | The box at the top where you type the value | The **City** box |

When a job runs the notebook on a schedule, it can supply the value for you.

![The same six orders give Pune 3 orders worth 10,800 and Delhi 2 orders worth 1,200. Only the city parameter changes.](assets/city-widget.svg)

## How Python and SQL share data

| Notebook feature | Purpose |
|---|---|
| **Spark session** (`spark`) | Gives your notebook access to Spark. Variables and temporary views last for the session. |
| **Magic command** | Changes what a cell does. For example, `%sql` runs SQL in a Python notebook. |
| `display` | Shows rows in a table you can sort or chart. |

Each notebook has a default language. You can change it for individual cells. Detaching or stopping compute can end the session.

## What you need

- A Databricks Free Edition workspace.
- A new notebook with the default language **Python**, connected to **Serverless**.

## Exercise

### Step 1 — Mix Python and SQL

**Work in** · Notebook · **Cells 01–03**

One notebook can use more than one language. A **temporary view** is a named query that lasts for your session, so SQL can read a DataFrame that Python made.

1. Run **Cell 01 · Create orders and a temporary view**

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

1. Run **Cell 04 · Create the city widget**

```python
dbutils.widgets.text("city", "Pune", "City")
```

**Expected:** a **City** box at the top of the notebook.

2. Run **Cell 05 · Filter by the parameter**

```python
from pyspark.sql import functions as F

city = dbutils.widgets.get("city")
city_orders = orders.where(F.col("city") == city)
print(city, city_orders.count(), city_orders.agg(F.sum("amount")).first()[0])
```

Read `dbutils.widgets.get("city")` as “give me whatever is in the City box.” The value always arrives as text.

**Expected:** `Pune 3 10800`.

3. Type `Delhi` in the **City** box.
4. Run **Cell 05** again.

**Expected:** `Delhi 2 1200`. The code did not change.

5. Run **Cell 06 · Use the parameter in SQL**

```python
display(spark.sql(
    "SELECT order_id, amount FROM orders_view WHERE city = :city ORDER BY order_id",
    args={"city": dbutils.widgets.get("city")}))
```

**Expected:** `O2` 500 and `O5` 700.

`:city` is a **parameter marker**. Spark passes the value separately from the SQL text, so a value can't change the query. Don't build SQL by joining strings with user input.

### Step 3 — Handle a wrong value

**Work in** · Notebook · **Cell 07**

If you type a city that has no orders, a job could still report success. A check in the code prevents that. **Cell 07 deliberately fails** for Chennai so the missing data is visible.

1. Type `Chennai` in the **City** box.
2. Run **Cell 07 · Fail on an unknown city**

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

## Review

<details>
<summary><b>Check your understanding</b></summary>

1. Why can SQL read `orders_view`?
2. What does a widget value's type look like in Python?
3. Why use a parameter marker in SQL?

</details>

<details>
<summary><b>Is a temporary view a table?</b></summary>

No. It stores a query, not data, and it disappears when your session ends.

</details>

## References

- [Widgets](https://docs.databricks.com/aws/en/notebooks/widgets)
- [Parameter markers](https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-parameter-marker)
- [Develop code in notebooks](https://docs.databricks.com/aws/en/notebooks/notebooks-code)

---

[Course map](../../../README.md) · **Next** · [03.01 — Evolution of data platforms](../../03_unity_catalog/01_evolution_of_data_platforms/lesson.md)
