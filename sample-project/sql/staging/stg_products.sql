SELECT
  product_id,
  sku,
  TRIM(name)                       AS name,
  TRIM(category)                   AS category,
  TRIM(department)                 AS department,
  CAST(unit_price_usd AS DECIMAL(10,2)) AS unit_price_usd
FROM raw.products
