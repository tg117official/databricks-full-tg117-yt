# Databricks notebook source
# MAGIC %sql
# MAGIC -- Cell 01 · Create the Bronze tables
# MAGIC CREATE TABLE IF NOT EXISTS workspace.ecomsphere_bronze.customers (
# MAGIC   customer_id STRING,
# MAGIC   first_name STRING,
# MAGIC   last_name STRING,
# MAGIC   email STRING,
# MAGIC   city STRING,
# MAGIC   country STRING,
# MAGIC   updated_at STRING,
# MAGIC   _ingest_ts TIMESTAMP,
# MAGIC   _source_file STRING
# MAGIC );
# MAGIC
# MAGIC CREATE TABLE IF NOT EXISTS workspace.ecomsphere_bronze.products (
# MAGIC   product_id STRING,
# MAGIC   product_name STRING,
# MAGIC   category STRING,
# MAGIC   unit_price STRING,
# MAGIC   updated_at STRING,
# MAGIC   _ingest_ts TIMESTAMP,
# MAGIC   _source_file STRING
# MAGIC );
# MAGIC
# MAGIC CREATE TABLE IF NOT EXISTS workspace.ecomsphere_bronze.orders (
# MAGIC   order_id STRING,
# MAGIC   order_line STRING,
# MAGIC   order_ts STRING,
# MAGIC   customer_id STRING,
# MAGIC   product_id STRING,
# MAGIC   quantity STRING,
# MAGIC   unit_price STRING,
# MAGIC   status STRING,
# MAGIC   _ingest_ts TIMESTAMP,
# MAGIC   _source_file STRING
# MAGIC );

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Cell 02 · Load customers
# MAGIC COPY INTO workspace.ecomsphere_bronze.customers
# MAGIC FROM (
# MAGIC   SELECT *,
# MAGIC          current_timestamp() AS _ingest_ts,
# MAGIC          _metadata.file_path AS _source_file
# MAGIC   FROM '/Volumes/workspace/ecomsphere_raw/source_files/customers'
# MAGIC )
# MAGIC FILEFORMAT = CSV
# MAGIC FORMAT_OPTIONS ('header' = 'true');

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Cell 03 · Load products
# MAGIC COPY INTO workspace.ecomsphere_bronze.products
# MAGIC FROM (
# MAGIC   SELECT *,
# MAGIC          current_timestamp() AS _ingest_ts,
# MAGIC          _metadata.file_path AS _source_file
# MAGIC   FROM '/Volumes/workspace/ecomsphere_raw/source_files/products'
# MAGIC )
# MAGIC FILEFORMAT = CSV
# MAGIC FORMAT_OPTIONS ('header' = 'true');

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Cell 04 · Load orders
# MAGIC COPY INTO workspace.ecomsphere_bronze.orders
# MAGIC FROM (
# MAGIC   SELECT *,
# MAGIC          current_timestamp() AS _ingest_ts,
# MAGIC          _metadata.file_path AS _source_file
# MAGIC   FROM '/Volumes/workspace/ecomsphere_raw/source_files/orders'
# MAGIC )
# MAGIC FILEFORMAT = CSV
# MAGIC FORMAT_OPTIONS ('header' = 'true');

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Cell 05 · Check the Bronze counts
# MAGIC SELECT 'customers' AS table_name, COUNT(*) AS rows, COUNT(_source_file) AS rows_with_source FROM workspace.ecomsphere_bronze.customers
# MAGIC UNION ALL
# MAGIC SELECT 'products', COUNT(*), COUNT(_source_file) FROM workspace.ecomsphere_bronze.products
# MAGIC UNION ALL
# MAGIC SELECT 'orders', COUNT(*), COUNT(_source_file) FROM workspace.ecomsphere_bronze.orders;
