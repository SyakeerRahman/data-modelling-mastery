# Lab 1 — SCD Type 2 by hand

**Goal:** Take the Pebble & Co customer dimension and convert it to SCD Type 2 — then watch what happens to historical reports when a customer's country changes.

**Time:** ~40 min.

**You'll practice:** designing Type 2 columns, the insert-and-expire pattern, querying with point-in-time semantics.

**Prereq:** Beginner tier complete. `marts.fact_orders` and `marts.dim_customer` exist.

---

## Step 1 — Build the Type 2 customer dimension

We'll add `valid_from`, `valid_to`, and `is_current` columns. The natural key stays; the surrogate key now identifies a *version* of the customer, not the customer itself.

```sql
CREATE OR REPLACE TABLE marts.dim_customer_scd2 AS
SELECT
  ROW_NUMBER() OVER (ORDER BY customer_id)  AS customer_sk,
  customer_id,
  email,
  full_name,
  country,
  signup_date,
  CAST('2024-01-01' AS DATE)    AS valid_from,
  CAST('9999-12-31' AS DATE)    AS valid_to,
  TRUE                           AS is_current
FROM marts.dim_customer;
```

Verify:

```sql
SELECT customer_id, country, valid_from, valid_to, is_current
FROM marts.dim_customer_scd2
ORDER BY customer_id;
```

Ten rows, all current, all valid from 2024-01-01 to 9999-12-31.

## Step 2 — Simulate a country change

On 2024-04-01, Ada (C100) moves from UK to US. This is the moment Type 2 earns its keep.

**Expire the old row:**

```sql
UPDATE marts.dim_customer_scd2
SET
  valid_to   = DATE '2024-04-01',
  is_current = FALSE
WHERE customer_id = 'C100' AND is_current;
```

**Insert the new version:**

```sql
INSERT INTO marts.dim_customer_scd2
SELECT
  (SELECT MAX(customer_sk) FROM marts.dim_customer_scd2) + 1 AS customer_sk,
  'C100'                                                      AS customer_id,
  'ada@example.com'                                           AS email,
  'Ada Lovelace'                                              AS full_name,
  'US'                                                        AS country,
  DATE '2023-01-12'                                           AS signup_date,
  DATE '2024-04-01'                                           AS valid_from,
  DATE '9999-12-31'                                           AS valid_to,
  TRUE                                                        AS is_current;
```

Verify Ada now has two rows:

```sql
SELECT customer_sk, customer_id, country, valid_from, valid_to, is_current
FROM marts.dim_customer_scd2
WHERE customer_id = 'C100';
```

Two rows. One for the UK era (expired), one for the US era (current).

## Step 3 — A current-only report

Most reports just want "as it is today." Filter `is_current`:

```sql
SELECT d.country, COUNT(*) AS n_customers
FROM marts.dim_customer_scd2 d
WHERE d.is_current
GROUP BY d.country;
```

Ada is counted as US.

## Step 4 — A point-in-time report

The interesting one. "What was each order's customer country *at the time of the order*?"

```sql
SELECT
  o.order_id,
  o.order_ts,
  d.country  AS customer_country_at_order
FROM raw.orders o
JOIN marts.dim_customer_scd2 d
  ON o.customer_id = d.customer_id
 AND CAST(o.order_ts AS DATE) BETWEEN d.valid_from AND d.valid_to
WHERE o.customer_id = 'C100'
ORDER BY o.order_ts;
```

Ada's orders before 2024-04-01 show country = UK. Orders after show country = US. Same customer; the right country for the right moment.

## Step 5 — Aggregate revenue by country, historically correct

```sql
SELECT
  d.country,
  EXTRACT('month' FROM CAST(o.order_ts AS DATE)) AS month,
  SUM(oi.quantity * oi.unit_price_usd) AS revenue
FROM raw.orders      o
JOIN raw.order_items oi ON o.order_id = oi.order_id
JOIN marts.dim_customer_scd2 d
  ON o.customer_id = d.customer_id
 AND CAST(o.order_ts AS DATE) BETWEEN d.valid_from AND d.valid_to
WHERE o.status = 'completed'
GROUP BY d.country, EXTRACT('month' FROM CAST(o.order_ts AS DATE))
ORDER BY month, d.country;
```

Ada's February and March orders attribute to UK. Her April orders (if any) attribute to US. **This is the report that's impossible without Type 2.**

## Break it on purpose

Forget the BETWEEN clause:

```sql
SELECT
  o.order_id, d.country
FROM raw.orders o
JOIN marts.dim_customer_scd2 d ON o.customer_id = d.customer_id
WHERE o.customer_id = 'C100';
```

Each of Ada's orders now appears *twice* — once joined to UK Ada, once joined to US Ada. **Forgetting the date-range condition on a Type 2 join silently doubles your row count.** This is the second-most-common dimensional modelling bug after wrong grain.

Now break the high date sentinel. Some pipelines use NULL for "still current" instead of `9999-12-31`:

```sql
UPDATE marts.dim_customer_scd2 SET valid_to = NULL WHERE is_current;
```

Re-run the point-in-time query. Watch all current-version rows disappear. `BETWEEN d.valid_from AND NULL` is `NULL`, which is not `TRUE`. **This is why we use `9999-12-31`.** Restore:

```sql
UPDATE marts.dim_customer_scd2 SET valid_to = DATE '9999-12-31' WHERE valid_to IS NULL;
```

## Checkpoint

1. Why does the surrogate key change for the new version of a customer, but the natural key stays the same?
2. When would you `JOIN ... ON ... AND is_current` versus `JOIN ... ON ... AND <date> BETWEEN valid_from AND valid_to`? Give an example query for each.
3. What goes wrong if you use NULL instead of `9999-12-31` for "still current"?
4. If a fact table stores `customer_sk` (the version-specific SK), do you need the BETWEEN clause when joining? Why or why not?

→ Next: [lab-02-star-vs-snowflake.md](lab-02-star-vs-snowflake.md)
