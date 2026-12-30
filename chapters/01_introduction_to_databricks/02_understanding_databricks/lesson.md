# 01.02 — Understanding Databricks

## What does Databricks manage for you?

You have Python code in one place, a SQL query in another and a folder of data. Who runs the code? How do both tools find the same table? What happens to that table when the work finishes?

**Databricks** brings code, compute, data access and scheduling into a shared platform. A **workspace** is the web application where you use these tools.

```mermaid
flowchart TD
    U["Workspace · write code or SQL"] --> C["Control plane · coordinate the request"]
    C --> N["Notebook compute · run Spark code"]
    C --> W["SQL warehouse · run queries"]
    N --> T["Cloud storage · files and Delta tables"]
    W --> T
```

## Where does the work happen?

| Part | What it does | Example |
|---|---|---|
| Control plane | Hosts the web application and coordinates work | You open a notebook and submit a command |
| Compute plane | Supplies processing power and memory | Spark reads rows, groups them and writes a result |
| Storage | Keeps persistent data | A Delta table is still there after compute stops |

**Unity Catalog** gives the table a name and enforces access rules. A notebook and a SQL warehouse can use the same table name even though they run on different compute.

## What survives a restart?

Imagine a notebook processes files for two hours each day. Compute and storage have separate lifetimes.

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

In **Free Edition**, Databricks manages the serverless compute. With classic compute, administrators can also choose machine types and configure clusters. Both approaches separate running code from keeping data.

## References

- [High-level architecture](https://docs.databricks.com/aws/en/getting-started/high-level-architecture)
- [What is Databricks?](https://docs.databricks.com/aws/en/introduction/)

---

[Course map](../../../README.md) · **Next** · [01.03 — Databricks ecosystem and workspace tour](../03_databricks_ecosystem/lesson.md)
