SELECT
  ROW_NUMBER() OVER (ORDER BY customer_id) AS customer_sk,
  customer_id,
  email,
  first_name,
  last_name,
  first_name || ' ' || last_name AS full_name,
  country,
  signup_date
FROM staging.stg_customers
