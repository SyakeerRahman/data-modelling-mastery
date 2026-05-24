SELECT
  order_item_id,
  order_id,
  product_id,
  CAST(quantity AS INTEGER)              AS quantity,
  CAST(unit_price_usd AS DECIMAL(10,2))  AS unit_price_usd,
  CAST(quantity * unit_price_usd AS DECIMAL(12,2)) AS line_amount_usd
FROM raw.order_items
