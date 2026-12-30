# Databricks Data Engineering Full Course — TG117

Build a sales dashboard for **EcomSphere**, an online shop. Can you explain how **1,030 incoming order lines** become **902 lines that count towards revenue**?

[Start with the first lesson](chapters/01_introduction_to_databricks/01_evolution_of_data_platforms/lesson.md) · [Open the project](projects/ecomsphere/README.md) · [Get the CSV files](projects/ecomsphere/datasets/)

## Before you start

You’ll need Python, SQL and basic PySpark. Chapter 02 walks you through Databricks Free Edition. Paid features and design examples are marked in the lessons.

1. Open a lesson below and read **What you need** before starting a lab.
2. Follow **Work in** to choose a notebook, the SQL editor, a pipeline source file or a job screen. In a notebook, switch SQL cells to **SQL**.
3. Run the numbered cells in order. Compare each result with **Expected**. Some cells deliberately fail so you can see how to recover.

> [!IMPORTANT]
> Keep the Chapter 06 files and tables for Chapters 10 and 12. Keep the job from 10.01 for 10.02 and 10.03. Open **Restart the lab** only when you want to reset the practice data.

## Course map

### 01 · Databricks and the lakehouse

Follow an order from file to report. You’ll use **Spark, Delta Lake and Unity Catalog**.

- [01.01 — Evolution of data platforms](chapters/01_introduction_to_databricks/01_evolution_of_data_platforms/lesson.md)
- [01.02 — Understanding Databricks](chapters/01_introduction_to_databricks/02_understanding_databricks/lesson.md)
- [01.03 — Databricks ecosystem](chapters/01_introduction_to_databricks/03_databricks_ecosystem/lesson.md)

### 02 · Workspace and compute

Run a notebook for different cities. You’ll use **Workspace, serverless compute and widgets**.

- [02.01 — Workspace setup](chapters/02_workspace_compute_notebooks/01_workspace_setup/lesson.md)
- [02.02 — Compute architecture](chapters/02_workspace_compute_notebooks/02_compute_architecture/lesson.md)
- [02.03 — Working with notebooks](chapters/02_workspace_compute_notebooks/03_working_with_notebooks/lesson.md)

### 03 · Unity Catalog

Find the right table and control access. You’ll use **Catalog Explorer, volumes, views and lineage**.

- [03.01 — Unity Catalog architecture](chapters/03_unity_catalog/01_unity_catalog_architecture/lesson.md)
- [03.02 — Data objects and storage](chapters/03_unity_catalog/02_data_objects_and_storage/lesson.md)
- [03.03 — Governance and lineage](chapters/03_unity_catalog/03_governance_and_lineage/lesson.md)

### 04 · Delta Lake

Trace a write, recover a table and retry safely. You’ll use **History, time travel, MERGE and VACUUM**.

- [04.01 — Delta Lake fundamentals](chapters/04_delta_lake/01_delta_lake_fundamentals/lesson.md)
- [04.02 — ACID and CRUD operations](chapters/04_delta_lake/02_acid_and_crud/lesson.md)
- [04.03 — History and time travel](chapters/04_delta_lake/03_history_and_time_travel/lesson.md)
- [04.04 — Schema management](chapters/04_delta_lake/04_schema_management/lesson.md)
- [04.05 — MERGE and idempotency](chapters/04_delta_lake/05_merge_and_idempotency/lesson.md)
- [04.06 — VACUUM and retention](chapters/04_delta_lake/06_vacuum_and_retention/lesson.md)

### 05 · Ingestion and transformation

Read files and find a missing sale. You’ll use **Spark DataFrames and joins**.

- [05.01 — Data sources and ingestion](chapters/05_data_ingestion_and_transformation/01_data_sources_and_ingestion/lesson.md)
- [05.02 — Spark read and write](chapters/05_data_ingestion_and_transformation/02_spark_read_and_write/lesson.md)
- [05.03 — Data transformation](chapters/05_data_ingestion_and_transformation/03_data_transformation/lesson.md)

### 06 · Build EcomSphere

Turn three CSVs into daily sales. You’ll use **COPY INTO and Bronze, Silver and Gold Delta tables**.

- [06.01 — Architecture and Bronze layer](chapters/06_medallion_architecture/01_architecture_and_bronze/lesson.md)
- [06.02 — Silver layer and data quality](chapters/06_medallion_architecture/02_silver_and_data_quality/lesson.md)
- [06.03 — Gold layer and data modeling](chapters/06_medallion_architecture/03_gold_and_data_modeling/lesson.md)

### 07 · Incremental processing

Apply changes and keep customer history. You’ll use **Watermarks, MERGE and Change Data Feed**.

- [07.01 — Incremental loading](chapters/07_incremental_processing_and_cdc/01_incremental_loading/lesson.md)
- [07.02 — Change Data Capture](chapters/07_incremental_processing_and_cdc/02_change_data_capture/lesson.md)
- [07.03 — Change Data Feed](chapters/07_incremental_processing_and_cdc/03_change_data_feed/lesson.md)
- [07.04 — Slowly Changing Dimensions](chapters/07_incremental_processing_and_cdc/04_slowly_changing_dimensions/lesson.md)

### 08 · Streaming

Load new orders and recover after a schema change. You’ll use **Structured Streaming and Auto Loader**.

- [08.01 — Structured Streaming fundamentals](chapters/08_structured_streaming_and_auto_loader/01_structured_streaming/lesson.md)
- [08.02 — Auto Loader](chapters/08_structured_streaming_and_auto_loader/02_auto_loader/lesson.md)
- [08.03 — Streaming reliability](chapters/08_structured_streaming_and_auto_loader/03_streaming_reliability/lesson.md)

### 09 · Declarative pipelines

Define tables and track failed rules. You’ll use **Lakeflow Spark Declarative Pipelines**.

- [09.01 — Declarative pipeline fundamentals](chapters/09_lakeflow_declarative_pipelines/01_declarative_pipeline_fundamentals/lesson.md)
- [09.02 — Building declarative pipelines](chapters/09_lakeflow_declarative_pipelines/02_building_declarative_pipelines/lesson.md)
- [09.03 — Data quality and monitoring](chapters/09_lakeflow_declarative_pipelines/03_data_quality_and_monitoring/lesson.md)

### 10 · Jobs

Schedule the project and repair a failed check. You’ll use **Lakeflow Jobs**.

- [10.01 — Jobs and task dependencies](chapters/10_lakeflow_jobs/01_jobs_and_task_dependencies/lesson.md)
- [10.02 — Parameterization and scheduling](chapters/10_lakeflow_jobs/02_parameterization_and_scheduling/lesson.md)
- [10.03 — Reliability and operational monitoring](chapters/10_lakeflow_jobs/03_reliability_and_monitoring/lesson.md)

### 11 · Performance

Inspect files, query plans and actual execution. You’ll use **OPTIMIZE, liquid clustering and query profiles**.

- [11.01 — File management](chapters/11_performance_optimization/01_file_management/lesson.md)
- [11.02 — Data layout optimization](chapters/11_performance_optimization/02_data_layout_optimization/lesson.md)
- [11.03 — Compute and query optimization](chapters/11_performance_optimization/03_compute_and_query_optimization/lesson.md)

### 12 · Analytics and deployment

Share sales results and plan a production change. Use **Databricks SQL and AI/BI dashboards**. Explore deployment with **bundles** as a design example.

- [12.01 — Databricks SQL](chapters/12_sql_analytics_and_deployment/01_databricks_sql/lesson.md)
- [12.02 — AI/BI dashboards](chapters/12_sql_analytics_and_deployment/02_ai_bi_dashboards/lesson.md)
- [12.03 — Enterprise deployment overview](chapters/12_sql_analytics_and_deployment/03_enterprise_deployment/lesson.md)

Quizzes are added as the course is released.
