# Databricks notebook source
# Cell 01 · Read the job parameter
dbutils.widgets.text("min_order_lines", "1000", "Minimum Silver order lines")
min_order_lines = int(dbutils.widgets.get("min_order_lines"))

# COMMAND ----------

# Cell 02 · Count Silver and quarantine, and pass the result to the job
silver = spark.table("workspace.ecomsphere_silver.orders").count()
quarantine = spark.table("workspace.ecomsphere_silver.orders_quarantine").count()
print("silver:", silver, "quarantine:", quarantine)
dbutils.jobs.taskValues.set(key="quarantine_rows", value=quarantine)

# COMMAND ----------

# Cell 03 · Fail when too few rows arrive
if silver < min_order_lines:
    raise ValueError(f"Silver has {silver} order lines; at least {min_order_lines} expected")
