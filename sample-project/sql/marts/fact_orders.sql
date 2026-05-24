SELECT
  ROW_NUMBER() OVER (ORDER BY oi.order_item_id) AS order_line_sk,
  o.order_id,
  oi.order_item_id,
  dd.date_sk        AS order_date_sk,
  dc.customer_sk,
  dp.product_sk,
  ds.store_sk,
  oi.quantity,
  oi.unit_price_usd,
  oi.line_amount_usd,
  o.status          AS order_status
FROM staging.stg_order_items oi
JOIN staging.stg_orders     o  ON oi.order_id    = o.order_id
JOIN marts.dim_date         dd ON o.order_date   = dd.date
JOIN marts.dim_customer     dc ON o.customer_id  = dc.customer_id
JOIN marts.dim_product      dp ON oi.product_id  = dp.product_id
JOIN marts.dim_store        ds ON o.store_id     = ds.store_id
