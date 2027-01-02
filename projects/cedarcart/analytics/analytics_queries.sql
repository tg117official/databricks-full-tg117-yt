-- CedarCart business queries on the Gold tables.

-- Run one statement at a time in SQL Editor.
-- Check the dashboard total, then include the line count in the result.
SELECT SUM(revenue) AS revenue
FROM cedarcart.cedarcart_gold.sales;

SELECT COUNT(*) AS order_lines, SUM(revenue) AS revenue
FROM cedarcart.cedarcart_gold.sales;

-- Revenue by category
SELECT category, SUM(revenue) AS revenue
FROM cedarcart.cedarcart_gold.sales
GROUP BY category
ORDER BY revenue DESC;

-- Running revenue by day
SELECT order_date, revenue,
       SUM(revenue) OVER (ORDER BY order_date) AS running_revenue
FROM cedarcart.cedarcart_gold.daily_sales
ORDER BY order_date;

-- Top 3 products in each category
WITH product_revenue AS (
  SELECT category, product_name, SUM(revenue) AS revenue
  FROM cedarcart.cedarcart_gold.sales
  GROUP BY category, product_name
)
SELECT * FROM product_revenue
QUALIFY ROW_NUMBER() OVER (PARTITION BY category ORDER BY revenue DESC) <= 3
ORDER BY category, revenue DESC;

-- One definition of category sales
CREATE OR REPLACE VIEW cedarcart.cedarcart_gold.category_sales
COMMENT 'Revenue by category, cancelled orders excluded' AS
SELECT category,
       COUNT(DISTINCT order_id) AS orders,
       SUM(quantity) AS units,
       SUM(revenue) AS revenue
FROM cedarcart.cedarcart_gold.sales
WHERE status <> 'cancelled'
GROUP BY category;

-- Check the view after creating it.
SELECT COUNT(*) AS categories, SUM(revenue) AS revenue
FROM cedarcart.cedarcart_gold.category_sales;
