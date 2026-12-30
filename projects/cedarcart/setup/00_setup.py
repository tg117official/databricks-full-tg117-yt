# Databricks notebook source
# Cell 01 · Create the schemas and the volume
for schema in ["cedarcart_raw", "cedarcart_bronze", "cedarcart_silver", "cedarcart_gold"]:
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS workspace.{schema}")
spark.sql("CREATE VOLUME IF NOT EXISTS workspace.cedarcart_raw.source_files")

# COMMAND ----------

# Cell 02 · Create one folder for each source
root = "/Volumes/workspace/cedarcart_raw/source_files"
for source in ["customers", "products", "orders"]:
    dbutils.fs.mkdirs(f"{root}/{source}")

# COMMAND ----------

# Cell 03 · Check the uploaded files (upload each CSV into its folder first)
for source, expected in [("customers", 105), ("products", 52), ("orders", 1030)]:
    rows = spark.read.option("header", True).csv(f"{root}/{source}").count()
    print(source, rows, "OK" if rows == expected else f"expected {expected}")
