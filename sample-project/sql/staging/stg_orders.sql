SELECT
  order_id,
  customer_id,
  store_id,
  CAST(order_ts AS TIMESTAMP)   AS order_ts,
  CAST(order_ts AS DATE)        AS order_date,
  LOWER(status)                 AS status
FROM raw.orders
