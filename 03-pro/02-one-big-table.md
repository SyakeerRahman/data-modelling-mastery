# 2. One Big Table (OBT)

## The one-sentence answer

OBT collapses a star schema into a single denormalized wide table — facts and all dimension attributes joined together — making queries trivial at the cost of storage and freshness.

## What it looks like

The star:

```
fact_orders + dim_customer + dim_product + dim_store + dim_date
```

The OBT:

```
obt_orders (
  order_line_sk,
  order_id, order_item_id,
  order_date, order_year, order_month, order_quarter, is_weekend,
  customer_id, customer_email, customer_country, customer_signup_date,
  product_id, product_sku, product_name, product_category, product_department,
  store_id, store_name, store_city, store_country,
  quantity, unit_price_usd, line_amount_usd, order_status
)
```

One row per order line. Every attribute from every dimension flattened onto it.

## Why this works now

OBT looks like a step backward — isn't this exactly what we de-normalized away from in beginner-tier? Yes, deliberately. Three things changed:

1. **Columnar storage.** Snowflake, BigQuery, Redshift, DuckDB store column-by-column. Repeating `'Drinkware'` a million times compresses to almost nothing. The 1990s assumption that wide tables waste disk is wrong on a modern warehouse.
2. **Compute is the bottleneck, not storage.** Joins cost compute. Avoiding joins makes queries faster, even though it makes the table fatter.
3. **BI tools want flatness.** Looker, Tableau, Metabase — they all work best against a single wide table. Joins in SQL are easy; joins in a BI semantic layer are a maintenance burden.

## When OBT is right

- Single team owns the table.
- Fewer than ~50 columns.
- One business process per OBT (don't mix orders and shipments in one OBT).
- Source updates are batched (daily/hourly), not streamed.
- Your warehouse is columnar.

## When OBT is wrong

- Many teams need different subsets — you'll end up rebuilding the OBT N times with N filters, and they'll drift.
- The dimension changes frequently (Type 2 churn). Every dimension change means rewriting the OBT rows that reference it.
- You need point-in-time historical queries with rich dimension history. OBT freezes attributes at fact-load time, so historical correctness depends entirely on which dimension version you joined.
- You have many facts that share the same dimensions. The dimensions are conformed in a star; in OBT you re-flatten the same attributes onto every fact.

## Building OBT from a star

The pattern is just a single big SELECT:

```sql
CREATE OR REPLACE TABLE marts.obt_orders AS
SELECT
  f.order_line_sk,
  f.order_id,
  f.order_item_id,

  -- date attributes
  dd.date           AS order_date,
  dd.year           AS order_year,
  dd.month          AS order_month,
  dd.quarter        AS order_quarter,
  dd.is_weekend,

  -- customer attributes
  c.customer_id,
  c.email           AS customer_email,
  c.country         AS customer_country,
  c.signup_date     AS customer_signup_date,

  -- product attributes
  p.product_id,
  p.sku             AS product_sku,
  p.name            AS product_name,
  p.category        AS product_category,
  p.department      AS product_department,

  -- store attributes
  s.store_id,
  s.name            AS store_name,
  s.city            AS store_city,
  s.country         AS store_country,

  -- measures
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

The hard part isn't the SELECT. It's the *naming convention* (prefix attributes with their source dim to avoid clashes) and the *grain discipline* (the OBT inherits the fact's grain — don't accidentally widen it).

## Querying OBT

The whole point — no joins:

```sql
SELECT
  customer_country, product_department,
  SUM(line_amount_usd) AS revenue
FROM marts.obt_orders
WHERE order_year = 2024
  AND order_status = 'completed'
GROUP BY 1, 2;
```

Compare to the same query against the star (three joins). The OBT version is faster, simpler, and a junior analyst can write it without a tour of the schema.

## OBT and stars together

OBT does not replace stars. Many warehouses keep both:

- **Star layer** — the conformed truth. Owned by data engineering.
- **OBT layer** — flattened views for specific business questions. Owned by analytics.

OBT is downstream of the star. When the star changes, OBT regenerates. The star is the single source of truth; OBT is a presentation layer.

## Common pitfalls

- Building OBT directly off raw tables, skipping a star. You lose conformed dimensions and end up with N inconsistent OBTs.
- Putting two business processes (orders + returns) in one OBT to "join them later." You destroyed the grain. Build two OBTs and union or join at query time.
- Letting the OBT drift from the star. They need to be rebuilt together; a stale OBT is worse than no OBT.
- Wide-column-name collisions. `country` from `dim_customer` and `country` from `dim_store` need different names. Prefix with the source dim.

## What's next

How modelling has to flex when data arrives in two different shapes at the same time: stream and batch.

→ [03-stream-and-batch.md](03-stream-and-batch.md)
