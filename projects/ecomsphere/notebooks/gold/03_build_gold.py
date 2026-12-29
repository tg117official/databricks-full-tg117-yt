# Databricks notebook source
# MAGIC %sql
# MAGIC -- Cell 01 · Create the sales table
# MAGIC CREATE OR REPLACE TABLE workspace.ecomsphere_gold.sales AS
# MAGIC SELECT o.order_id,
# MAGIC        o.order_line,
# MAGIC        CAST(o.order_ts AS DATE) AS order_date,
# MAGIC        o.status,
# MAGIC        o.customer_id,
# MAGIC        concat_ws(' ', c.first_name, c.last_name) AS customer_name,
# MAGIC        c.city,
# MAGIC        o.product_id,
# MAGIC        p.product_name,
# MAGIC        p.category,
# MAGIC        o.quantity,
# MAGIC        o.unit_price,
# MAGIC        CAST(CASE WHEN o.status = 'cancelled' THEN 0
# MAGIC                  ELSE o.quantity * o.unit_price END AS DECIMAL(12,2)) AS revenue
# MAGIC FROM workspace.ecomsphere_silver.orders o
# MAGIC JOIN workspace.ecomsphere_silver.customers c ON o.customer_id = c.customer_id
# MAGIC JOIN workspace.ecomsphere_silver.products p ON o.product_id = p.product_id;

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Cell 02 · Check one row per order line
# MAGIC SELECT COUNT(*) AS rows,
# MAGIC        COUNT(DISTINCT order_id, order_line) AS order_lines,
# MAGIC        SUM(revenue) AS revenue
# MAGIC FROM workspace.ecomsphere_gold.sales;

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Cell 03 · Create the daily sales table
# MAGIC CREATE OR REPLACE TABLE workspace.ecomsphere_gold.daily_sales AS
# MAGIC SELECT order_date,
# MAGIC        COUNT(DISTINCT order_id) AS orders,
# MAGIC        COUNT(*) AS order_lines,
# MAGIC        SUM(quantity) AS units,
# MAGIC        SUM(revenue) AS revenue
# MAGIC FROM workspace.ecomsphere_gold.sales
# MAGIC WHERE status <> 'cancelled'
# MAGIC GROUP BY order_date;

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Cell 04 · Compare Silver with Gold
# MAGIC SELECT 'silver' AS source, COUNT(*) AS order_lines, SUM(quantity * unit_price) AS revenue
# MAGIC FROM workspace.ecomsphere_silver.orders WHERE status <> 'cancelled'
# MAGIC UNION ALL
# MAGIC SELECT 'gold.sales', COUNT(*), SUM(revenue)
# MAGIC FROM workspace.ecomsphere_gold.sales WHERE status <> 'cancelled'
# MAGIC UNION ALL
# MAGIC SELECT 'gold.daily_sales', SUM(order_lines), SUM(revenue)
# MAGIC FROM workspace.ecomsphere_gold.daily_sales;
