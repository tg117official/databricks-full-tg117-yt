# 01.01 — Understanding Databricks

## What is Databricks?

Suppose you have some Python code, a SQL query and a folder of data. Something has to run the code, both tools have to find the same data, and your results need to be there tomorrow.

**Databricks** is a platform that brings these together. You write code, run it, control who can use the data and schedule the work in one place. You do this in a **workspace**, which is the web application you open in your browser.

## What happens when you run something?

Your request passes from the workspace to something that does the work, which then reads or writes data.

```mermaid
flowchart TD
    U["Workspace · write code or SQL"] --> C["Control plane · coordinate the request"]
    C --> N["Notebook compute · run Spark code"]
    C --> W["SQL warehouse · run queries"]
    N --> T["Cloud storage · files and Delta tables"]
    W --> T
```

## Where does the work happen?

**Compute** means the computers that do the work. Databricks keeps it separate from **storage**, where your data stays.

| Part | What it does | Example |
|---|---|---|
| Control plane | Hosts the web application and coordinates work | You open a notebook and submit a command |
| Compute plane | Supplies processing power and memory | Spark reads rows, groups them and writes a result |
| Storage | Keeps persistent data | A Delta table is still there after compute stops |

**Unity Catalog** is the part of Databricks that gives each table a name and controls who can use it. A notebook and a SQL warehouse can use the same table name even though they run on different compute.

## What survives a restart?

Imagine a notebook processes files for two hours each day, and then its compute stops. What is still there the next day? Anything saved in storage stays. Anything held only in the compute’s memory is lost.

```mermaid
flowchart LR
    A["Start compute"] --> B["Save a table"]
    B --> C["Stop compute"]
    C --> D["New session<br/>Read the table"]
```

| Item | After you start a fresh session |
|---|---|
| Saved notebook | Open it again in Workspace |
| Python variable in memory | Run the defining cell again |
| Table saved in persistent storage | Query it by name, with permission |

In **Free Edition**, Databricks manages the compute for you. This is called **serverless** compute. With **classic** compute, administrators can also choose machine types and set up clusters, which are groups of machines. Both approaches separate running code from keeping data.

## References

- [High-level architecture](https://docs.databricks.com/aws/en/getting-started/high-level-architecture)
- [What is Databricks?](https://docs.databricks.com/aws/en/introduction/)

---

[Course map](../../../README.md) · **Next** · [01.02 — Databricks ecosystem and workspace tour](../02_databricks_ecosystem/lesson.md)
