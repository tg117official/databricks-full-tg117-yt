# 01.01 — Evolution of data platforms

**Concept**

## Why do two reports disagree?

**Databricks** is a cloud platform where teams bring data together, process it and control who can use it for reports and AI.

EcomSphere is an online shop. A customer returns an order worth **700**. The team updates the sales file, but the report still shows yesterday’s total.

| Where you look | Before the return | After the return |
|---|---:|---:|
| File in the data lake | 4,900 | **4,200** |
| Report in the warehouse | 4,900 | **4,900** |

Both teams did the arithmetic correctly. They read different copies. How can they use the same corrected sales data?

## Why teams used two systems

The shop’s order database handles individual transactions. This is **online transaction processing (OLTP)**. A sales report has a different job. It reads many orders to answer one question.

| Design | What it holds | What the team needs to watch |
|---|---|---|
| **Data warehouse** | Tables shaped for fast SQL reports | Preparing every new kind of raw data takes work |
| **Data lake** | Low-cost storage for files of many kinds | Plain files alone cannot protect a whole table during a write |
| **Lakehouse** | Files with a reliable table layer | Teams still need shared rules and permissions |

Warehouses work well for **structured** rows like orders. A lake also holds **semi-structured** JSON events and **unstructured** product photos. Modern warehouses can handle more formats too.

To use both systems, teams often copy cleaned data into a warehouse. Each copy needs access rules. If the copy job fails, the report falls behind.

## Follow the 700 return

```mermaid
flowchart TD
    A["Return of 700"] --> B["Lake file · 4,200"]
    B -. "Copy delayed" .-> C["Warehouse · 4,900"]
    A --> D["Shared Delta table · 4,200"]
    D --> E["SQL report · 4,200"]
    D --> F["Analysis · 4,200"]
```

With two copies, the team must rerun the copy and check both totals. With a shared table, both teams can read the corrected **4,200** on their next query.

## What makes the shared table reliable?

**Delta Lake** adds table rules and a history of changes to files in cloud storage.

| Risk with plain files | What Delta Lake adds |
|---|---|
| A job stops halfway or two writes clash | Transactions publish complete changes and detect conflicts |
| A file has an unexpected column or type | Schema checks catch incompatible writes |
| One order needs a correction | Update, delete and merge operations handle the file changes |
| A report changed unexpectedly | Table history helps you trace a change and recover earlier data while it is available |

A **catalog** manages access and tracks where data came from. Teams can still make copies when needed.

In this course, you’ll turn customer, product and order files into a sales dashboard. First, see how the tables stay available when the machines doing the work stop.

## Check your understanding

1. Which limit of plain files did transactions fix?
2. Why did teams keep both a lake and a warehouse?
3. What does the table layer add to file storage?

## FAQ

<details>
<summary><b>Has the warehouse disappeared?</b></summary>

No. Warehousing work, such as modeling and fast SQL, still matters. A lakehouse does that work on lake storage.

</details>

<details>
<summary><b>Is the lakehouse a product?</b></summary>

It is a design. Databricks is one platform that implements it, and others offer their own.

</details>

## References

- [What is a data lakehouse?](https://docs.databricks.com/aws/en/lakehouse/)
- [Delta Lake on Databricks](https://docs.databricks.com/aws/en/delta/)

---

**Next** · [01.02 — Understanding Databricks](../02_understanding_databricks/lesson.md)
