# Lab 3 — Same question, two models

**Goal:** Answer the same business question against the 3NF source and the star schema, then compare the SQL and the query plan.

**Time:** ~25 min.

**You'll practice:** reading SQL critically, using `EXPLAIN`, articulating why a star is easier even when both are correct.

**Prereq:** Lab 2 complete; `marts.fact_orders` and the dimensions exist.

---

## The question

> What was the top-selling product category, by revenue, in March 2024 in the UK?

Three filters, one aggregate. Sounds simple. Let's see how each model handles it.

## Step 1 — Against the raw 3NF tables

```sql
SELECT
  p.category,
  SUM(oi.quantity * oi.unit_price_usd) AS revenue
FROM raw.order_items oi
JOIN raw.orders     o  ON oi.order_id    = o.order_id
JOIN raw.products   p  ON oi.product_id  = p.product_id
JOIN raw.stores     s  ON o.store_id     = s.store_id
WHERE s.country = 'UK'
  AND CAST(o.order_ts AS DATE) BETWEEN DATE '2024-03-01' AND DATE '2024-03-31'
  AND o.status = 'completed'
GROUP BY p.category
ORDER BY revenue DESC
LIMIT 1;
```

Run it. Note the answer.

Notice:
- Four joins.
- Date logic is inline (`CAST(... AS DATE) BETWEEN ...`).
- Revenue arithmetic is inline (`SUM(qty * price)`).
- `status = 'completed'` filter is on the orders header.

## Step 2 — Against the star schema

```sql
SELECT
  p.category,
  SUM(f.line_amount_usd) AS revenue
FROM marts.fact_orders f
JOIN marts.dim_product p ON f.product_sk    = p.product_sk
JOIN marts.dim_store   s ON f.store_sk      = s.store_sk
JOIN marts.dim_date   dd ON f.order_date_sk = dd.date_sk
WHERE s.country = 'UK'
  AND dd.year = 2024 AND dd.month = 3
  AND f.order_status = 'completed'
GROUP BY p.category
ORDER BY revenue DESC
LIMIT 1;
```

Run it. The answer should match Step 1.

Notice:
- Three joins (date dimension replaces inline date logic).
- Date filter is `dd.year = ... AND dd.month = ...` — readable, indexable.
- Revenue is pre-computed in `line_amount_usd`.
- Country filter happens on the dimension, not on a join through orders → stores.

## Step 3 — Look at the plans

```sql
EXPLAIN ANALYZE
SELECT ... -- Step 1 query
;

EXPLAIN ANALYZE
SELECT ... -- Step 2 query
;
```

For the tiny sample, the runtime difference is microseconds. But look at the **shape** of the plans: the star query has fewer join nodes and simpler filters. At one million orders, that gap grows.

## Step 4 — A harder question

> Compare US vs UK revenue per month for 2024, broken down by department.

Try writing this against the raw tables first. Notice how many joins and how much inline date logic appears.

Now against the star:

```sql
SELECT
  dd.month_name,
  s.country,
  p.department,
  SUM(f.line_amount_usd) AS revenue
FROM marts.fact_orders f
JOIN marts.dim_product p ON f.product_sk    = p.product_sk
JOIN marts.dim_store   s ON f.store_sk      = s.store_sk
JOIN marts.dim_date   dd ON f.order_date_sk = dd.date_sk
WHERE dd.year = 2024
  AND f.order_status = 'completed'
GROUP BY dd.month_name, s.country, p.department
ORDER BY dd.month, s.country, p.department;
```

Three group-by attributes, all coming directly from dimensions. No CASE statements, no date math, no derived columns. **This is what a star schema buys you.**

## Break it on purpose

Run the star query but `JOIN` instead of `LEFT JOIN` a dimension that has no match — like trying to add a `dim_promotion` that doesn't exist:

```sql
-- This will error, which is the point:
SELECT ... FROM marts.fact_orders f
JOIN marts.dim_promotion prom ON f.promo_sk = prom.promo_sk
...;
```

The error message is your friend. The star schema makes missing references *loud*. In the 3NF version, a typo'd join condition can silently return wrong results.

## Checkpoint

1. List two things the star query expressed more concisely than the 3NF query. For each, name the modelling decision that made it possible.
2. The 3NF query and the star query both returned the same number. Will they always? Under what conditions would they diverge?
3. If you wanted to add a "year-over-year" comparison, which model makes it easier and why?
4. The star schema duplicates customer data across every fact row that references that customer. What does the warehouse give back in exchange?

→ Next tier: [../../02-amateur/README.md](../../02-amateur/README.md)
