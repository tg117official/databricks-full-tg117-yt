# 01.02 — Understanding Databricks

**Concept**

## Why keep ten machines running for a two-hour job?

EcomSphere processes orders for two hours each night. If the only copy of the data lives on the cluster’s temporary disks, shutting down the cluster risks losing it.

**Storage** keeps the files. **Compute** runs the code. Databricks lets you stop the compute and keep the tables in cloud storage.

## Follow one nightly load

```mermaid
flowchart TD
    W["Workspace · start the load"] --> S["Spark · total the orders"]
    F["Order files"] --> S
    S --> T["Daily sales · Delta table"]
    U["Unity Catalog"] -. "Controls access" .-> F
    U -. "Tracks lineage" .-> T
```

| Component | Job | What happens after the load? |
|---|---|---|
| **Apache Spark** | Splits processing across machines | Compute can stop |
| **Delta Lake** | Records table changes in a transaction log | Data files and the log stay in cloud storage |
| **Unity Catalog** | Manages names, permissions and lineage, the links between inputs and outputs | Other authorized teams can find and read the table |

**Photon** can speed up supported SQL and DataFrame operations. Two teams can use different compute to query the same saved result.

## Where does the work happen?

| Plane | What happens there | Who manages it? |
|---|---|---|
| **Control plane** | You open the workspace in a browser or connect from an IDE. Services manage notebooks and schedule jobs. | Databricks |
| **Compute plane** | Machines run the notebook code or a query from a reporting tool. | Databricks for serverless, your team configures classic compute in your cloud account |

Databricks runs on AWS, Azure and Google Cloud. Microsoft offers **Azure Databricks** as a first-party service.

## Two hours of work in both cases

| Choice | Machines | Hours running per day | Machine-hours |
|---|---:|---:|---:|
| Always on | 10 | 24 | **240** |
| Stop after the job | 10 | 2 | **20** |

The job still takes **2 hours**. Machine-hours add up the time across all ten machines. This example illustrates usage. Storage charges continue, and actual prices depend on the cloud, machine type and compute option.

## Check your understanding

1. What does Spark do, and what does Delta Lake do?
2. Why can two teams read one table with separate compute?
3. Which plane runs your notebook's code?

## FAQ

<details>
<summary><b>Is Databricks the same as Apache Spark?</b></summary>

No. Spark is an open-source engine. Databricks runs an improved Spark and adds storage, governance, orchestration, SQL, and development tools around it.

</details>

## References

- [High-level architecture](https://docs.databricks.com/aws/en/getting-started/high-level-architecture)
- [What is Databricks?](https://docs.databricks.com/aws/en/introduction/)

---

**Next** · [01.03 — Databricks ecosystem](../03_databricks_ecosystem/lesson.md)
