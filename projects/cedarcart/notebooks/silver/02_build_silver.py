# Databricks notebook source
# Cell 01 · Standardize and check customers
from pyspark.sql import functions as F
from pyspark.sql.window import Window

country = F.upper(F.trim("country"))

customers_checked = (spark.table("cedarcart.cedarcart_bronze.customers")
    .withColumn("email", F.lower(F.trim("email")))
    .withColumn("country", F.when(country.isin("IN", "INDIA"), "India").otherwise(F.trim("country")))
    .withColumn("dq_reason",
        F.when(F.col("customer_id").isNull(), "missing_customer_id")
         .when(F.col("email").isNull() | ~F.col("email").contains("@"), "invalid_email")))

# COMMAND ----------

# Cell 02 · Save rejected customers
(customers_checked.where("dq_reason IS NOT NULL")
    .write.mode("overwrite")
    .saveAsTable("cedarcart.cedarcart_silver.customers_quarantine"))

# COMMAND ----------

# Cell 03 · Keep the latest row per customer
latest = Window.partitionBy("customer_id").orderBy(F.col("updated_at").desc())

(customers_checked.where("dq_reason IS NULL")
    .withColumn("row_number", F.row_number().over(latest))
    .where("row_number = 1")
    .select("customer_id", "first_name", "last_name", "email", "city", "country",
            F.col("updated_at").cast("timestamp").alias("updated_at"))
    .write.mode("overwrite")
    .saveAsTable("cedarcart.cedarcart_silver.customers"))

print(spark.table("cedarcart.cedarcart_silver.customers").count(),
      spark.table("cedarcart.cedarcart_silver.customers_quarantine").count())

# COMMAND ----------

# Cell 04 · Build Silver products
products_checked = (spark.table("cedarcart.cedarcart_bronze.products")
    .withColumn("category", F.initcap(F.trim("category")))
    .withColumn("dq_reason",
        F.when(F.col("product_name").isNull() | (F.trim("product_name") == ""), "missing_product_name")
         .when(F.expr("try_cast(unit_price AS DECIMAL(10,2)) <= 0"), "non_positive_price")))

(products_checked.where("dq_reason IS NOT NULL")
    .write.mode("overwrite")
    .saveAsTable("cedarcart.cedarcart_silver.products_quarantine"))

(products_checked.where("dq_reason IS NULL")
    .select("product_id", "product_name", "category",
            F.col("unit_price").cast("decimal(10,2)").alias("unit_price"),
            F.col("updated_at").cast("timestamp").alias("updated_at"))
    .write.mode("overwrite")
    .saveAsTable("cedarcart.cedarcart_silver.products"))

print(spark.table("cedarcart.cedarcart_silver.products").count(),
      spark.table("cedarcart.cedarcart_silver.products_quarantine").count())

# COMMAND ----------

# Cell 05 · Remove duplicates and check the rules
business_columns = ["order_id", "order_line", "order_ts", "customer_id",
                    "product_id", "quantity", "unit_price", "status"]

known_customers = spark.table("cedarcart.cedarcart_silver.customers").select("customer_id", F.lit(True).alias("has_customer"))
known_products = spark.table("cedarcart.cedarcart_silver.products").select("product_id", F.lit(True).alias("has_product"))

orders_checked = (spark.table("cedarcart.cedarcart_bronze.orders")
    .dropDuplicates(business_columns)
    .join(known_customers, "customer_id", "left")
    .join(known_products, "product_id", "left")
    .withColumn("dq_reason",
        F.when(F.expr("try_cast(order_ts AS TIMESTAMP)").isNull(), "invalid_order_ts")
         .when(F.expr("coalesce(try_cast(quantity AS INT), 0) <= 0"), "non_positive_quantity")
         .when(F.col("has_customer").isNull(), "unknown_customer")
         .when(F.col("has_product").isNull(), "unknown_product"))
    .drop("has_customer", "has_product"))

# COMMAND ----------

# Cell 06 · Save Silver orders and quarantine
(orders_checked.where("dq_reason IS NOT NULL")
    .write.mode("overwrite")
    .saveAsTable("cedarcart.cedarcart_silver.orders_quarantine"))

(orders_checked.where("dq_reason IS NULL")
    .select("order_id",
            F.col("order_line").cast("int").alias("order_line"),
            F.col("order_ts").cast("timestamp").alias("order_ts"),
            "customer_id", "product_id",
            F.col("quantity").cast("int").alias("quantity"),
            F.col("unit_price").cast("decimal(10,2)").alias("unit_price"),
            F.lower(F.trim("status")).alias("status"))
    .write.mode("overwrite")
    .saveAsTable("cedarcart.cedarcart_silver.orders"))

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Cell 07 · Count the rejected lines by reason
# MAGIC SELECT dq_reason, COUNT(*) AS rows
# MAGIC FROM cedarcart.cedarcart_silver.orders_quarantine
# MAGIC GROUP BY dq_reason
# MAGIC ORDER BY dq_reason;

# COMMAND ----------

# Cell 08 · Reconcile Bronze with Silver and quarantine
rows = []
for source in ["customers", "products", "orders"]:
    bronze = spark.table(f"cedarcart.cedarcart_bronze.{source}").count()
    silver = spark.table(f"cedarcart.cedarcart_silver.{source}").count()
    quarantine = spark.table(f"cedarcart.cedarcart_silver.{source}_quarantine").count()
    rows.append((source, bronze, silver, quarantine, bronze - silver - quarantine))

display(spark.createDataFrame(rows, ["source", "bronze", "silver", "quarantine", "duplicates_or_older"]))

# COMMAND ----------

# Cell 09 · Check the order lines against Bronze
bronze_orders = spark.table("cedarcart.cedarcart_bronze.orders")
groups = bronze_orders.groupBy(*business_columns).count()
repeats = groups.selectExpr("coalesce(sum(count - 1), 0) AS extra").first()["extra"]
accepted = spark.table("cedarcart.cedarcart_silver.orders").count()
rejected = spark.table("cedarcart.cedarcart_silver.orders_quarantine").count()
print(accepted, rejected, repeats)
if accepted + rejected + repeats != bronze_orders.count():
    raise ValueError("Some order lines are missing or counted twice")
