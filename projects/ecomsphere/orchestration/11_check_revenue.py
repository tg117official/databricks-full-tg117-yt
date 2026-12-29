# Databricks notebook source
# Cell 01 · Compare Gold revenue with Silver
silver = spark.sql("""
    SELECT SUM(quantity * unit_price) AS revenue
    FROM workspace.ecomsphere_silver.orders WHERE status <> 'cancelled'
""").first()[0]
gold = spark.sql("SELECT SUM(revenue) FROM workspace.ecomsphere_gold.daily_sales").first()[0]
print("silver:", silver, "gold:", gold)
if silver != gold:
    raise ValueError(f"Revenue differs: Silver {silver}, Gold {gold}")
