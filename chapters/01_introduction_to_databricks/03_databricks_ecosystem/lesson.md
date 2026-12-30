# 01.03 — Databricks ecosystem

**Free Edition**

## Where did the dashboard get its number?

EcomSphere reports **6,109,390.00** in sales. To explain that number, a data engineer needs to follow an order from its file to the report.

This is a preview. You build the tables in Chapter 06, schedule the work in Chapter 10 and create the dashboard in Chapter 12.

## The Databricks platform map

Read across the middle to follow the data. The bands above and below show who runs the work and who controls access.

![A volume feeds Bronze, Silver and Gold. Lakeflow Jobs runs the work. Unity Catalog governs files and tables. A SQL warehouse serves the dashboard.](assets/platform-map.svg)

| Need | Component and purpose | Chapter |
|---|---|---|
| Write and run code | **Notebooks** hold Python and SQL. **Spark** processes the rows. | 02 |
| Govern data | **Unity Catalog** controls access and shows lineage. A **volume** holds files. | 03 |
| Store tables | **Delta Lake** keeps a history of changes. | 04 |
| Bring in data | **COPY INTO** loads the project files. **Lakeflow Connect** covers other sources such as databases and apps. | 05–06 |
| Process changes | **MERGE** updates rows. **Auto Loader** finds new files. | 07–08 |
| Define datasets | **Lakeflow Spark Declarative Pipelines** works out which dataset to build first. | 09 |
| Coordinate work | **Lakeflow Jobs** runs tasks on demand or on a schedule and helps you repair failures. | 10 |
| Tune a query | The **query profile** shows where execution time goes. | 11 |
| Serve a report | **Databricks SQL** runs queries on a **SQL warehouse**. **AI/BI dashboards** display the results. | 12 |

Databricks also offers Genie for questions in plain English, coding assistants and tools for building AI applications.

## Follow order `O00001`, line 2

| Stage | What happens to this line? |
|---|---|
| File → Bronze | Keep product `P042`, quantity `3`, unit price `2,630.00` and status `completed`. Record the file and load time. |
| Silver | Check the date, quantity, customer and product. This line passes. |
| Gold | The line counts as a sale. **3 × 2,630.00 = 7,890.00**. |
| Report | This line contributes **7,890.00** to the total across 902 included lines. |

The job also loads 105 customer rows and 52 product rows. They describe the sales. The sales calculation starts with the **1,030 order lines**.

## Preview the finished project

With an empty workspace, use this table as a preview and continue to Chapter 02. The query below needs the Gold table from Chapter 06.

| Look at | In the workspace | What it shows |
|---|---|---|
| The three CSV files | **Catalog** → `ecomsphere_raw` → **Volumes** | Files with governed paths |
| The Bronze tables | **Catalog** → `ecomsphere_bronze` | Raw rows with load time and file name |
| The rejected rows | **Catalog** → `ecomsphere_silver` → `orders_quarantine` | 20 order lines, each with a reason |
| The sales table | **Catalog** → `ecomsphere_gold` → `sales` → **Lineage** | Which tables it came from |
| The job | **Jobs & Pipelines** → `ecomsphere_daily` | The order of the steps |
| The report | **SQL Editor** | Revenue from the Gold table |

<details>
<summary><b>Optional check after Chapter 06 · run the revenue query</b></summary>

1. In the SQL editor, run **Cell 01**.

**Cell 01 · One revenue figure**

```sql
SELECT SUM(revenue) AS revenue
FROM workspace.ecomsphere_gold.sales;
```

**Expected:** 6,109,390.00.

</details>

## What if yesterday’s revenue is missing?

Data engineers also monitor runs, fix failures and manage cost. Start with the first place the data could be missing.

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

---

**Next** · [02.01 — Workspace setup](../../02_workspace_compute_notebooks/01_workspace_setup/lesson.md)
