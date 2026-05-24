SELECT
  customer_id,
  LOWER(TRIM(email))      AS email,
  TRIM(first_name)        AS first_name,
  TRIM(last_name)         AS last_name,
  UPPER(country)          AS country,
  CAST(signup_date AS DATE) AS signup_date
FROM raw.customers
