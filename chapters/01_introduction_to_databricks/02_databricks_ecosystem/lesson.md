# 01.02 — Databricks ecosystem and workspace tour

## Where do I go in Databricks?

Databricks has many names in its sidebar, and it isn’t obvious which one to open. Start with what you want to do, such as finding your code or checking why last night’s run failed.

The map below links each kind of task to its place.

![Workspace for code, Catalog for data, Compute for execution, Jobs and Pipelines for automation, SQL Editor for queries and Dashboards for sharing.](assets/platform-map.svg)

## Tour the sidebar

Open a Databricks Free Edition workspace to follow along, or use the map above. You can do this tour with an empty workspace. Use the sidebar to find the items below.

| I want to… | Open | Look for |
|---|---|---|
| Find code | **Workspace** | Your home folder, notebooks and Git folders |
| Find data | **Catalog** | Expand a catalog to see its schemas. Expand a schema to see tables, views or volumes |
| See what runs code | **Compute** | Compute options available to your account. Free Edition uses serverless compute |
| Automate work | **Jobs & Pipelines** | Jobs for tasks and schedules, pipelines for datasets and their dependencies |
| Ask a SQL question | **SQL Editor** | The query pane and SQL warehouse selector |
| Share a result | **Dashboards** | Saved dashboards or the option to create one |

An empty list means you have no visible items there yet. You can still identify which component you would use.

## How do the names fit together?

Here is what the main names mean.

- **Unity Catalog** manages access to data. **Catalog Explorer** is the screen you use to browse it.
- **Lakeflow Jobs** decides when tasks run. **Lakeflow Spark Declarative Pipelines** works out how to refresh datasets from their definitions.
- **Databricks SQL** runs queries on a SQL warehouse. **AI/BI dashboards** present results as charts and tables.
- **Mosaic AI** supports building and using AI applications. A data engineer can prepare **governed** data, meaning data with controlled access, for a model without having to train it.

## Where do I look when something is wrong?

A data engineer often switches between these screens.

| If… | Check |
|---|---|
| Your code is missing | **Workspace** |
| The code opens but a table is missing | The table name and your access in **Catalog** |
| A scheduled task failed | Its run in **Jobs & Pipelines** |

## References

- [What is Databricks?](https://docs.databricks.com/aws/en/introduction/)
- [Lakeflow](https://docs.databricks.com/aws/en/data-engineering/)

---

[Course map](../../../README.md) · **Next** · [02.01 — Workspace setup](../../02_workspace_compute_notebooks/01_workspace_setup/lesson.md)
