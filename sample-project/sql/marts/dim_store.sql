SELECT
  ROW_NUMBER() OVER (ORDER BY store_id) AS store_sk,
  store_id,
  name,
  city,
  country,
  opened_date
FROM staging.stg_stores
