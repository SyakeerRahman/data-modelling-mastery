# Lab 3 — Collapse the star to OBT, with reconciliation

**Goal:** Build a One Big Table from the existing star, run reconciliation queries against both, and feel the simplicity-vs-flexibility trade firsthand.

**Time:** ~45 min.

**You'll practice:** OBT construction, naming-prefix discipline, reconciliation testing, identifying the queries OBT cannot handle.

**Prereq:** Beginner and amateur tiers complete. The star exists.

---

## Step 1 — Build the OBT

```sql
CREATE SCHEMA IF NOT EXISTS obt;

CREATE OR REPLACE TABLE obt.orders AS
SELECT
  f.order_line_sk,
  f.order_id,
  f.order_item_id,

  dd.date           AS order_date,
  dd.year           AS order_year,
  dd.month          AS order_month,
  dd.month_name     AS order_month_name,
  dd.quarter        AS order_quarter,
  dd.is_weekend,

  c.customer_id,
  c.email           AS customer_email,
  c.full_name       AS customer_full_name,
  c.country         AS customer_country,
  c.signup_date     AS customer_signup_date,

  p.product_id,
  p.sku             AS product_sku,
  p.name            AS product_name,
  p.category        AS product_category,
  p.department      AS product_department,

  s.store_id,
  s.name            AS store_name,
  s.city            AS store_city,
  s.country         AS store_country,

  f.quantity,
  f.unit_price_usd,
  f.line_amount_usd,
  f.order_status
FROM marts.fact_orders f
JOIN marts.dim_date     dd ON f.order_date_sk = dd.date_sk
JOIN marts.dim_customer c  ON f.customer_sk   = c.customer_sk
JOIN marts.dim_product  p  ON f.product_sk    = p.product_sk
JOIN marts.dim_store    s  ON f.store_sk      = s.store_sk;
```

Verify the grain held:

```sql
SELECT COUNT(*) FROM marts.fact_orders;   -- the star
SELECT COUNT(*) FROM obt.orders;           -- should be equal
```

Equal = grain preserved. If not, a dimension join inflated or dropped rows — the most common OBT-build bug.

## Step 2 — Same question, two shapes

**Star — three joins:**

```sql
SELECT
  c.country, p.department,
  SUM(f.line_amount_usd) AS revenue
FROM marts.fact_orders f
JOIN marts.dim_customer c ON f.customer_sk = c.customer_sk
JOIN marts.dim_product  p ON f.product_sk  = p.product_sk
WHERE f.order_status = 'completed'
GROUP BY 1, 2
ORDER BY revenue DESC;
```

**OBT — zero joins:**

```sql
SELECT
  customer_country, product_department,
  SUM(line_amount_usd) AS revenue
FROM obt.orders
WHERE order_status = 'completed'
GROUP BY 1, 2
ORDER BY revenue DESC;
```

Same answer. The OBT version is shorter, faster, and a non-engineer can write it.

## Step 3 — Reconciliation suite

Build a function that compares any aggregate between the two shapes. We'll use SQL directly:

```sql
WITH star AS (
  SELECT
    'completed-revenue-by-country' AS metric,
    s.country AS dim_val,
    SUM(f.line_amount_usd) AS val
  FROM marts.fact_orders f
  JOIN marts.dim_store s ON f.store_sk = s.store_sk
  WHERE f.order_status = 'completed'
  GROUP BY s.country
),
obt_q AS (
  SELECT
    'completed-revenue-by-country' AS metric,
    store_country AS dim_val,
    SUM(line_amount_usd) AS val
  FROM obt.orders
  WHERE order_status = 'completed'
  GROUP BY store_country
)
SELECT
  COALESCE(star.metric, obt_q.metric) AS metric,
  COALESCE(star.dim_val, obt_q.dim_val) AS dim_val,
  star.val   AS star_val,
  obt_q.val  AS obt_val,
  star.val - obt_q.val AS diff
FROM star FULL OUTER JOIN obt_q ON star.dim_val = obt_q.dim_val;
```

Every row should have `diff = 0`. If a diff appears, the OBT is wrong — usually a join dropped/inflated. Find it before any dashboard moves over.

## Step 4 — A question OBT struggles with

> For each customer, what was the country *at the time of each order*?

The OBT has *one* `customer_country` per row — whichever was current at the moment we built the OBT. If a customer moved between orders, the OBT loses that distinction.

The star can answer it (with SCD Type 2 on `dim_customer`). The OBT, as built here, cannot.

**Lesson:** OBT is great for current-state analysis. For point-in-time analysis, the OBT either (a) has the dim attributes frozen at fact-creation time (which the dim-load process can capture, but it doubles every dim change into an OBT rewrite), or (b) is paired with the original star for historical drill-down.

## Step 5 — Refresh strategy

Pretend a new order lands. The star rebuilds. The OBT now must rebuild too — otherwise it's stale.

Option A — full rebuild every load:

```sql
CREATE OR REPLACE TABLE obt.orders AS SELECT ... -- the whole SELECT
```

Simple, slow as the table grows.

Option B — incremental: detect what's new in the star and append to OBT:

```sql
INSERT INTO obt.orders
SELECT ...
FROM marts.fact_orders f
JOIN ...
WHERE f.order_line_sk NOT IN (SELECT order_line_sk FROM obt.orders);
```

Faster, but doesn't handle updates to existing dim rows (if a customer's country changes, the OBT rows pointing at them are now stale).

In production: option B for inserts, plus a periodic full rebuild (weekly?) to absorb dim changes. The cadence depends on how stale users can tolerate the OBT being.

## Break it on purpose

Without grain discipline, add a measure from a different grain:

```sql
-- This is what NOT to do:
SELECT order_line_sk,
       SUM(line_amount_usd) OVER (PARTITION BY order_id) AS order_total_usd
FROM obt.orders;
```

That `order_total_usd` is at order grain (one value per order). Putting it as a column on a per-line OBT means a `SUM(order_total_usd)` across all lines triple-counts. **Always: per-line measures live on the per-line OBT. Per-order measures need a per-order OBT.**

## Checkpoint

1. Why does the OBT need its column names prefixed (`customer_country`, `store_country`) instead of just `country`?
2. If the star contains 1M rows and the OBT contains 1M rows, what is the size difference on disk, on a columnar warehouse? Why?
3. Name two queries the star can answer that this OBT cannot.
4. You added a new dimension `dim_payment_method`. Walk through what changes in (a) the star, (b) the OBT, (c) the reconciliation queries.

→ Done with the pro tier. Back to: [../../README.md](../../README.md)
