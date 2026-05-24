SELECT
  ROW_NUMBER() OVER (ORDER BY product_id) AS product_sk,
  product_id,
  sku,
  name,
  category,
  department,
  unit_price_usd
FROM staging.stg_products
