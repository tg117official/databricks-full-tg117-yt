# 01.02 — Understanding Databricks

**Concept**

## A fixed cluster that is busy 2 hours a day

EcomSphere keeps data on the disks of a 10-machine cluster. The nightly job needs it for 2 hours, but the machines run for 24 so the data stays reachable. How does Databricks let you pay for compute only when you use it?

| Design | Machines on | Hours of real work |
|---|---:|---:|
| Data on the cluster's disks | 24 hours | 2 |
| Data in cloud storage, compute on demand | 2 hours | 2 |

## The big picture

**Databricks** is a cloud platform for data engineering, analytics, and AI. It is built on three ideas.

| Part | Role |
|---|---|
| **Apache Spark** | The engine that processes data in parallel on many machines |
| **Delta Lake** | The table format that stores data reliably in cloud storage |
| **Unity Catalog** | The layer that names, secures, and tracks the data |

**Separation of compute and storage** means data lives in cloud storage, and compute starts, reads it, writes it, and stops. Storage keeps costing a little; compute costs only while it runs.

## Who does what

| Name | What it is | What it is not |
|---|---|---|
| **Databricks** | The platform you work in | Not the same thing as Spark |
| **Spark** and **Photon** | Engines that process data. Photon is Databricks' faster engine for much SQL and DataFrame work | Not where data is stored |
| **Delta Lake** | The table format, with a transaction log | Not a database server |
| **Cloud storage** | Where the files physically are | Not the disks of your compute |
| **Unity Catalog** | Names, permissions, and lineage for data | Not the data itself |

A **workspace** is the web environment where a team works. Compute machines also have disks, but those are temporary and go away with the machine. Keep data you care about in cloud storage.

## Architecture

```mermaid
flowchart TD
    U["You: browser, IDE, BI tool"] --> CP["Control plane: workspace, notebooks, job scheduler, catalog"]
    CP --> CO["Compute plane: serverless or classic compute"]
    CO --> ST["Cloud storage: Delta tables and files"]
```

| Plane | What runs there | Who runs it |
|---|---|---|
| **Control plane** | The web application and services that manage your work | Databricks |
| **Compute plane** | The machines that process your data | Databricks (serverless) or your cloud account (classic) |

Databricks is available on AWS, Azure, and Google Cloud. On Azure it is called **Azure Databricks** and is a Microsoft first-party service.

## What this changes

- Two teams can use separate compute on the same table, without copying it.
- A large job can use many machines for a short time.
- Deleting a cluster does not delete the tables.

## Worked example

The nightly load takes 2 hours on 10 machines.

| Choice | Machine-hours each day |
|---|---:|
| Always-on cluster | 10 × 24 = 240 |
| Compute that stops after the job | 10 × 2 = 20 |

Real prices depend on the cloud, the machine type, and the kind of compute, but the shape of the saving holds.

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
