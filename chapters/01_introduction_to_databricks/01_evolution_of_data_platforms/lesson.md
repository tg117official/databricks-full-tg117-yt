# 01.01 — Evolution of data platforms

**Concept**

## Start here

**Databricks** is a cloud platform for data and AI. You use it to bring data in, process it, manage who can see it, and serve it to reports and applications.

In this course you build one project for **EcomSphere**, an online shop. Order, customer, and product files become trusted tables and then a sales dashboard.

```mermaid
flowchart LR
    S["Source files"] --> I["Ingest"] --> B["Bronze: as received"] --> Sv["Silver: cleaned"] --> G["Gold: ready to report"] --> R["SQL and dashboard"]
```

Databricks is built around a design called the **lakehouse**. This topic shows the problem that design solves.

| Term | Meaning | Example |
|---|---|---|
| **Source (OLTP) system** | A database that runs the business, one transaction at a time | The shop's order database |
| **Structured data** | Rows and columns with fixed types | An orders table |
| **Semi-structured data** | Data with named fields that can vary | A JSON click event |
| **Unstructured data** | No fields to query directly | A product photo |
| **Storage** | Where data is kept | Cloud object storage |
| **Compute** | Machines that process data | A cluster or a SQL warehouse |

## Two copies of the same sales, two answers

EcomSphere keeps orders in a warehouse for reports, and raw files in a data lake for data science. A late correction reaches only one copy, and the two now differ by 700. Why did platforms end up with two copies, and how can one be enough?

| System | Revenue for the same day |
|---|---:|
| Warehouse | 4,900 |
| Data lake | 4,200 |

## The big picture

| Platform | What it is | Good at | Struggles with |
|---|---|---|---|
| **Data warehouse** | A database built for analysis, with tables and a fixed schema | Fast, trusted SQL reports | Keeping very large raw files and images at low cost |
| **Data lake** | Files of any kind in cheap cloud storage | Scale, variety, machine learning | Plain files have no transactions; easy to fill with data nobody trusts |
| **Lakehouse** | Lake storage with a table layer that adds warehouse guarantees | One copy for reports and data science | Needs good governance and design, like any platform |

```mermaid
flowchart TD
    subgraph Two["Two-system design"]
        S1["Sources"] --> L1["Data lake"] --> W1["Data warehouse"] --> R1["Reports"]
        L1 --> M1["Data science"]
    end
    subgraph One["Lakehouse"]
        S2["Sources"] --> H["Lake storage + table layer"]
        H --> R2["Reports"]
        H --> M2["Data science"]
    end
```

## What went wrong with two systems

The warehouse came first. It handles structured business data well. Then data grew in volume and variety: clicks, logs, images, events. Lakes stored it cheaply, but plain files have gaps:

- A job that fails halfway leaves half-written data.
- Two writers can overwrite each other.
- Changing one row means rewriting files by hand.
- Nothing stops a wrong type or a missing column.

Modern warehouses handle more kinds of data than early ones. Still, many teams copied a cleaned part of the lake into a warehouse. Now there are two copies, two sets of permissions, and a pipeline between them that can fail.

## What the lakehouse adds

The **table layer**, such as Delta Lake, keeps the data in open files and adds:

| Addition | Fixes |
|---|---|
| Transactions | Half-written and clashing writes |
| Schema enforcement | Wrong types and columns |
| Updates, deletes, merges | Hand-rewriting files |
| Table history | No way to see or undo a change |

A **catalog** on top gives one place for permissions and lineage.

A lakehouse doesn't remove every copy. It removes the copy that exists only to move data between a lake and a warehouse.

## Worked example

A customer returns a 700 order on the next day.

| Design | Steps to correct every report |
|---|---|
| Lake plus warehouse | Fix the lake file, rerun the copy, check both |
| Lakehouse | Update one table; every reader sees the new version |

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
