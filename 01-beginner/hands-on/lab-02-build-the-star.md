# Lab 2 — Build the Pebble star schema, by hand

**Goal:** Turn the raw CSVs into a working star schema: dimensions, surrogate keys, a date dimension, and one fact table.

**Time:** ~45 min.

**You'll practice:** writing dimension SQL, generating surrogate keys, building a date dimension, declaring fact grain.

**Prereq:** Lab 1 complete; `python run.py --layer raw` has been run.

---

## Step 1 — Generate a date dimension from nothing

DuckDB can generate a date series:

```sql
CREATE SCHEMA IF NOT EXISTS marts;

CREATE OR REPLACE TABLE marts.dim_date AS
WITH days AS (
  SELECT UNNEST(generate_series(
    DATE '2024-01-01', DATE '2024-12-31', INTERVAL 1 DAY
  )) AS d
)
SELECT
  CAST(strftime(d, '%Y%m%d') AS INTEGER) AS date_sk,
  CAST(d AS DATE)                         AS date,
  EXTRACT('month' FROM d)                 AS month,
  strftime(d, '%B')                       AS month_name,
  EXTRACT('quarter' FROM d)               AS quarter,
  EXTRACT('year' FROM d)                  AS year,
  CASE WHEN EXTRACT('dow' FROM d) IN (0,6) THEN TRUE ELSE FALSE END AS is_weekend
FROM days;
```

Verify:

```sql
SELECT COUNT(*) FROM marts.dim_date;  -- should be 366 for 2024
SELECT * FROM marts.dim_date LIMIT 5;
```

## Step 2 — Build dim_customer with a surrogate key

```sql
CREATE OR REPLACE TABLE marts.dim_customer AS
SELECT
  ROW_NUMBER() OVER (ORDER BY customer_id) AS customer_sk,
  customer_id,                              -- natural key, kept
  LOWER(email)                              AS email,
  first_name,
  last_name,
  first_name || ' ' || last_name            AS full_name,
  UPPER(country)                            AS country,
  CAST(signup_date AS DATE)                 AS signup_date
FROM raw.customers;
```

Verify the surrogate key is unique:

```sql
SELECT COUNT(*) - COUNT(DISTINCT customer_sk) AS dupes
FROM marts.dim_customer;  -- should be 0
```

## Step 3 — Build dim_product and dim_store the same way

Adapt the pattern from Step 2 for `raw.products` and `raw.stores`. Each gets a surrogate key and keeps its natural key.

If you get stuck, the full SQL is in [sample-project/sql/marts/](../../sample-project/sql/marts/).

## Step 4 — Build fact_orders

Declare the grain first, in a comment:

```sql
-- grain: one row per order line item
```

Then:

```sql
CREATE OR REPLACE TABLE marts.fact_orders AS
SELECT
  ROW_NUMBER() OVER (ORDER BY oi.order_item_id) AS order_line_sk,
  o.order_id,
  oi.order_item_id,
  dd.date_sk        AS order_date_sk,
  dc.customer_sk,
  dp.product_sk,
  ds.store_sk,
  oi.quantity,
  CAST(oi.unit_price_usd AS DECIMAL(10,2))                  AS unit_price_usd,
  CAST(oi.quantity * oi.unit_price_usd AS DECIMAL(12,2))    AS line_amount_usd,
  LOWER(o.status)                                            AS order_status
FROM raw.order_items oi
JOIN raw.orders     o  ON oi.order_id    = o.order_id
JOIN marts.dim_date dd ON CAST(o.order_ts AS DATE) = dd.date
JOIN marts.dim_customer dc ON o.customer_id = dc.customer_id
JOIN marts.dim_product  dp ON oi.product_id = dp.product_id
JOIN marts.dim_store    ds ON o.store_id    = ds.store_id;
```

Verify the grain held:

```sql
SELECT COUNT(*) FROM raw.order_items;        -- source
SELECT COUNT(*) FROM marts.fact_orders;       -- should match
```

If they differ, a dimension join multiplied or dropped rows. That's the most common star-schema bug.

## Step 5 — Ask the star a real question

```sql
SELECT
  dd.month_name,
  ds.country,
  SUM(f.line_amount_usd) AS revenue,
  COUNT(DISTINCT f.order_id) AS orders
FROM marts.fact_orders f
JOIN marts.dim_date  dd ON f.order_date_sk = dd.date_sk
JOIN marts.dim_store ds ON f.store_sk      = ds.store_sk
WHERE f.order_status = 'completed'
GROUP BY 1, 2
ORDER BY dd.month_name, ds.country;
```

Read the query out loud. It should sound exactly like a business question.

## Break it on purpose

Drop the `WHERE f.order_status = 'completed'` filter and rerun. Compare the revenue numbers. The difference is what cancelled and returned orders would have been worth. **A star schema lets you ask "what if we counted those?" in seconds.**

Now break the grain on purpose. Add a duplicate row to `raw.order_items`:

```sql
INSERT INTO raw.order_items
SELECT * FROM raw.order_items WHERE order_item_id = 'OI9000';
```

Rebuild only the fact:

```sql
DROP TABLE marts.fact_orders;
-- run the CREATE TABLE marts.fact_orders ... statement again
```

Now `SELECT COUNT(*) FROM marts.fact_orders` will be 30 instead of 29. The grain is broken. Total revenue for order O5000 will be wrong. **This is how grain violations sneak in: through bad data, not bad SQL.**

Clean up:

```sql
DELETE FROM raw.order_items WHERE order_item_id = 'OI9000' AND ROWID = (
  SELECT MAX(ROWID) FROM raw.order_items WHERE order_item_id = 'OI9000'
);
```

## Checkpoint

1. Why does every dimension get a surrogate key, even when the natural key looks unique?
2. What is the grain of `fact_orders` and how would you change it to be "one row per order header" instead?
3. If you wanted to add a `dim_payment_method`, what would you need to add to (a) raw, (b) staging, (c) marts?
4. What goes wrong if your fact table joins a dimension on a non-unique column?

→ Next: [lab-03-query-and-compare.md](lab-03-query-and-compare.md)
