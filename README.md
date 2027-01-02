# Databricks Data Engineering Full Course — TG117

Learn one Databricks component at a time. Pick a topic below to see what it does, where to find it and how to check its behavior.

**Start anywhere in Chapters 01–11.** Each lab supplies its own sample data. A concept lesson needs no account. Most labs use Databricks Free Edition and assume basic Python, SQL and PySpark. The external storage exercise in 03.03 and the two-user lab in 03.04 use **paid Azure Databricks**.

[Start with the platform](chapters/01_introduction_to_databricks/01_understanding_databricks/lesson.md) · [Set up Free Edition](chapters/02_workspace_compute_notebooks/01_workspace_setup/lesson.md) · [Open the final project](projects/cedarcart/README.md)

## How to use a lesson

- **Concept** explains an idea with a diagram or comparison. **UI tour** shows where to look in the workspace.
- **POC** means proof of concept. Follow **Work in** to choose the right tool. In a notebook, select SQL for SQL blocks. Run the cells in order and compare the outputs with **Expected**.
- When a lab saves data, create its named catalog in **Catalog** → **Quick access** → **Catalogs** → **Create catalog**. For example, 08.01 uses `lab_0801.tg117_0801`. Keep practice data separate and check the names before cleanup.
- Chapter 12 shares one `cedarcart` catalog. Start with its three CSV files and keep the project tables through the final dashboard.

## Course map

### 01 · Introduction to Databricks

Understand what Databricks provides and where to find its tools.

- [01.01 — Understanding Databricks](chapters/01_introduction_to_databricks/01_understanding_databricks/lesson.md) · Concept
- [01.02 — Databricks ecosystem and workspace tour](chapters/01_introduction_to_databricks/02_databricks_ecosystem/lesson.md) · UI tour

### 02 · Workspace, compute and notebooks

Choose compute and run Python and SQL in one notebook.

- [02.01 — Workspace setup](chapters/02_workspace_compute_notebooks/01_workspace_setup/lesson.md) · Tour + POC
- [02.02 — Compute architecture](chapters/02_workspace_compute_notebooks/02_compute_architecture/lesson.md) · Concept
- [02.03 — Working with notebooks](chapters/02_workspace_compute_notebooks/03_working_with_notebooks/lesson.md) · POC

### 03 · Unity Catalog

Organize data, check access and trace dependencies.

- [03.01 — Evolution of data platforms](chapters/03_unity_catalog/01_evolution_of_data_platforms/lesson.md) · Concept
- [03.02 — Unity Catalog architecture](chapters/03_unity_catalog/02_unity_catalog_architecture/lesson.md) · Tour + POC
- [03.03 — Data objects and storage](chapters/03_unity_catalog/03_data_objects_and_storage/lesson.md) · Free Edition + Azure storage lab
- [03.04 — Governance and lineage](chapters/03_unity_catalog/04_governance_and_lineage/lesson.md) · Azure lab with two users

### 04 · Delta Lake

Inspect table versions, protect writes and handle retries.

- [04.01 — Delta Lake fundamentals](chapters/04_delta_lake/01_delta_lake_fundamentals/lesson.md) · POC
- [04.02 — ACID and CRUD operations](chapters/04_delta_lake/02_acid_and_crud/lesson.md) · POC
- [04.03 — History and time travel](chapters/04_delta_lake/03_history_and_time_travel/lesson.md) · POC
- [04.04 — Schema management](chapters/04_delta_lake/04_schema_management/lesson.md) · POC
- [04.05 — MERGE and idempotency](chapters/04_delta_lake/05_merge_and_idempotency/lesson.md) · POC
- [04.06 — VACUUM and retention](chapters/04_delta_lake/06_vacuum_and_retention/lesson.md) · POC

### 05 · Data ingestion and transformation

Read files with Spark and check how transformations change rows.

- [05.01 — Data sources and ingestion](chapters/05_data_ingestion_and_transformation/01_data_sources_and_ingestion/lesson.md) · POC
- [05.02 — Spark read and write](chapters/05_data_ingestion_and_transformation/02_spark_read_and_write/lesson.md) · POC
- [05.03 — Data transformation](chapters/05_data_ingestion_and_transformation/03_data_transformation/lesson.md) · POC

### 06 · Incremental processing and CDC

Select changes, apply events and preserve history.

- [06.01 — Incremental loading](chapters/06_incremental_processing_and_cdc/01_incremental_loading/lesson.md) · POC
- [06.02 — Change Data Capture](chapters/06_incremental_processing_and_cdc/02_change_data_capture/lesson.md) · POC
- [06.03 — Change Data Feed](chapters/06_incremental_processing_and_cdc/03_change_data_feed/lesson.md) · POC
- [06.04 — Slowly Changing Dimensions](chapters/06_incremental_processing_and_cdc/04_slowly_changing_dimensions/lesson.md) · POC

### 07 · Structured Streaming and Auto Loader

Process new rows and files, then restart safely.

- [07.01 — Structured Streaming fundamentals](chapters/07_structured_streaming_and_auto_loader/01_structured_streaming/lesson.md) · POC
- [07.02 — Auto Loader](chapters/07_structured_streaming_and_auto_loader/02_auto_loader/lesson.md) · POC
- [07.03 — Streaming reliability](chapters/07_structured_streaming_and_auto_loader/03_streaming_reliability/lesson.md) · POC

### 08 · Lakeflow Spark Declarative Pipelines

Define datasets and inspect their dependencies and quality rules.

- [08.01 — Declarative pipeline fundamentals](chapters/08_lakeflow_declarative_pipelines/01_declarative_pipeline_fundamentals/lesson.md) · Tour + POC
- [08.02 — Building declarative pipelines](chapters/08_lakeflow_declarative_pipelines/02_building_declarative_pipelines/lesson.md) · Tour + POC
- [08.03 — Data quality and monitoring](chapters/08_lakeflow_declarative_pipelines/03_data_quality_and_monitoring/lesson.md) · Tour + POC

### 09 · Lakeflow Jobs and orchestration

Connect tasks, pass values and repair a failed run.

- [09.01 — Jobs and task dependencies](chapters/09_lakeflow_jobs/01_jobs_and_task_dependencies/lesson.md) · Tour + POC
- [09.02 — Parameterization and scheduling](chapters/09_lakeflow_jobs/02_parameterization_and_scheduling/lesson.md) · Tour + POC
- [09.03 — Reliability and operational monitoring](chapters/09_lakeflow_jobs/03_reliability_and_monitoring/lesson.md) · Tour + POC

### 10 · Performance optimization

Compare file layouts and check query execution.

- [10.01 — File management](chapters/10_performance_optimization/01_file_management/lesson.md) · POC
- [10.02 — Data layout optimization](chapters/10_performance_optimization/02_data_layout_optimization/lesson.md) · POC
- [10.03 — Compute and query optimization](chapters/10_performance_optimization/03_compute_and_query_optimization/lesson.md) · Tour + POC

### 11 · Databricks SQL, dashboards and deployment

Query data, build an interactive dashboard and plan a deployment.

- [11.01 — Databricks SQL](chapters/11_sql_analytics_and_deployment/01_databricks_sql/lesson.md) · Tour + POC
- [11.02 — AI/BI dashboards](chapters/11_sql_analytics_and_deployment/02_ai_bi_dashboards/lesson.md) · Tour + POC
- [11.03 — Enterprise deployment overview](chapters/11_sql_analytics_and_deployment/03_enterprise_deployment/lesson.md) · Concept

### 12 · CedarCart · Medallion architecture project

Load three CSV files, validate the rows, publish sales totals and automate the pipeline.

- [12.01 — CedarCart setup and Bronze ingestion](chapters/12_medallion_architecture/01_architecture_and_bronze/lesson.md) · Project
- [12.02 — Silver tables and data quality](chapters/12_medallion_architecture/02_silver_and_data_quality/lesson.md) · Project
- [12.03 — Gold, orchestration and reporting](chapters/12_medallion_architecture/03_gold_and_data_modeling/lesson.md) · Project
