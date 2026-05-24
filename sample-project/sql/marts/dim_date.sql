WITH days AS (
  SELECT UNNEST(generate_series(DATE '2022-01-01', DATE '2025-12-31', INTERVAL 1 DAY)) AS d
)
SELECT
  CAST(strftime(d, '%Y%m%d') AS INTEGER)      AS date_sk,
  CAST(d AS DATE)                              AS date,
  EXTRACT('day' FROM d)                        AS day_of_month,
  strftime(d, '%A')                            AS day_of_week,
  EXTRACT('month' FROM d)                      AS month,
  strftime(d, '%B')                            AS month_name,
  EXTRACT('quarter' FROM d)                    AS quarter,
  EXTRACT('year' FROM d)                       AS year,
  CASE WHEN EXTRACT('dow' FROM d) IN (0,6) THEN TRUE ELSE FALSE END AS is_weekend
FROM days
