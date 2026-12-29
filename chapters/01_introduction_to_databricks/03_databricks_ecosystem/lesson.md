# 01.03 — Databricks ecosystem

**Free Edition**

## Many names, one pipeline

A new engineer hears notebooks, Unity Catalog, Lakeflow, Databricks SQL, and Genie, and can't tell which one does what. EcomSphere's finished pipeline turns 1,187 raw rows into one revenue figure of 6,109,390.00. Which part of the platform does each job along the way?

| Stage | Rows or result |
|---|---:|
| Raw rows in the three files: customers, products, and order lines together | 1,187 |
| Trusted rows after cleaning, all three together | 1,150 |
| Published revenue | 6,109,390.00 |

## The big picture

```mermaid
flowchart LR
    F["Files"] --> B["Bronze"] --> S["Silver"] --> G["Gold"] --> D["SQL and dashboard"]
    J["Lakeflow Jobs: run it on time"] -.-> B
    UC["Unity Catalog: names, access, lineage"] -.-> G
```

| Part | What it does | Where this course covers it |
|---|---|---|
| **Notebooks** | Write and run code | Chapter 02 |
| **Unity Catalog** | Organize, secure, and trace data | Chapter 03 |
| **Delta Lake** | Store reliable tables | Chapter 04 |
| **Lakeflow Connect** | Bring data in from databases and applications | Chapter 05 |
| **Lakeflow Spark Declarative Pipelines** | Define tables and let the platform run them | Chapter 09 |
| **Lakeflow Jobs** | Schedule and order the work | Chapter 10 |
| **Databricks SQL** and **AI/BI dashboards** | Query and show results | Chapter 12 |
| **AI features** such as Genie, assistants, and model tools | Ask in plain language, get coding help, build AI applications | Overview here |

## One path through the platform

| Term | Meaning |
|---|---|
| **Volume** | A governed folder for files |
| **Bronze, Silver, Gold** | Data as received, then cleaned, then ready to report |
| **Compute** | The machines that run your code and queries |
| **SQL warehouse** | Compute made for SQL queries and dashboards |
| **Job** | Steps that run in order, on a schedule or on demand |

```mermaid
flowchart TD
    F["Files in a volume"] -->|"Lakeflow Connect or Auto Loader"| B["Bronze tables"]
    B -->|"Spark and Photon"| S["Silver tables"]
    S --> G["Gold tables"]
    G -->|"SQL warehouse"| D["Databricks SQL and dashboard"]
```

Delta Lake stores the tables, Unity Catalog governs them and the files, and Lakeflow Jobs runs the steps in order.

## What a data engineer does

- Ingest data from sources.
- Clean it and check its quality.
- Model it for the people who use it.
- Orchestrate, monitor, and repair the pipeline.
- Control access and control cost.

## Walkthrough of the finished pipeline

You build this in Chapters 06, 10, and 12. You don't need it now: this is a preview of where each part appears.

| Look at | In the workspace | What it shows |
|---|---|---|
| The three CSV files | **Catalog** → `ecomsphere_raw` → **Volumes** | Files with governed paths |
| The Bronze tables | **Catalog** → `ecomsphere_bronze` | Raw rows with load time and file name |
| The rejected rows | **Catalog** → `ecomsphere_silver` → `orders_quarantine` | 20 order lines, each with a reason |
| The sales table | **Catalog** → `ecomsphere_gold` → `sales` → **Lineage** | Which tables it came from |
| The job | **Jobs & Pipelines** → `ecomsphere_daily` | The order of the steps |
| The report | **SQL Editor** | Revenue from the Gold table |

If you have already built the project, run this in the SQL editor:

**Cell 01 · One revenue figure**

```sql
SELECT SUM(revenue) AS revenue
FROM workspace.ecomsphere_gold.sales;
```

**Expected:** 6,109,390.00.

## Worked example: who does what

"Yesterday's revenue is missing from the dashboard."

| Question | Where to look |
|---|---|
| Did the job run? | Lakeflow Jobs run history |
| Did the file arrive? | The volume |
| Were rows rejected? | The quarantine table |
| Which tables feed the number? | Unity Catalog lineage |

## Check your understanding

1. Which part schedules the pipeline?
2. Where would you check who can read a table?
3. Name two tasks of a data engineer.

## FAQ

<details>
<summary><b>Do I need to learn every part before I start?</b></summary>

No. Notebooks, Delta tables, and Unity Catalog names are enough for the first project steps.

</details>

## References

- [What is Databricks?](https://docs.databricks.com/aws/en/introduction/)
- [Lakeflow](https://docs.databricks.com/aws/en/data-engineering/)
