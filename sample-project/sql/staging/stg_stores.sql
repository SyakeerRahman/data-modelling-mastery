SELECT
  store_id,
  TRIM(name)                    AS name,
  TRIM(city)                    AS city,
  UPPER(country)                AS country,
  CAST(opened_date AS DATE)     AS opened_date
FROM raw.stores
