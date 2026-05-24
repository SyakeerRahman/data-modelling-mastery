# 5. Aggregate tables and rollups

## The one-sentence answer

An aggregate table is a pre-summarized fact at a coarser grain — built to trade storage and freshness for query speed when the same summary is asked thousands of times.

## When to pre-aggregate

A rule of thumb in three parts:

- The query runs more than **100 times a day**.
- The base fact has more than **10 million rows**.
- The grain reduction is **1000× or more** (e.g. per-order → per-store-per-day).

Below those thresholds, the query optimizer is doing fine. Above them, pre-aggregating saves real money on warehouse compute.

## The pattern

For each common rollup dimension combination, build a sibling fact:

```
fact_orders                 (one row per order line)
fact_orders_daily           (one row per store, day)
fact_orders_monthly         (one row per store, month, product_category)
```

Each rollup is a coarser-grain fact with its own grain statement. The dimension keys still apply — just to fewer rows.

```sql
CREATE TABLE fact_orders_daily AS
SELECT
  dd.date_sk      AS order_date_sk,
  ds.store_sk,
  SUM(f.line_amount_usd) AS revenue,
  SUM(f.quantity)        AS units_sold,
  COUNT(DISTINCT f.order_id) AS orders
FROM fact_orders f
JOIN dim_date dd  ON f.order_date_sk = dd.date_sk
JOIN dim_store ds ON f.store_sk      = ds.store_sk
WHERE f.order_status = 'completed'
GROUP BY dd.date_sk, ds.store_sk;
```

Two foreign keys, three measures. A monthly dashboard query reads from this instead of `fact_orders`, scanning 1000× fewer rows.

## Aggregate navigation

Some BI tools (Mondrian, AtScale, Looker) automatically route queries to the coarsest applicable aggregate. If you query "revenue by store by day," it picks `fact_orders_daily`. If you query "revenue by customer by day," there's no matching aggregate, so it falls back to `fact_orders`.

If your stack doesn't have aggregate navigation, you build it into the SQL or the dbt model layer: an `int_orders_summary` model that the dashboard targets, and the model swaps to the aggregate when it can.

## Additivity matters

Only additive measures can be safely pre-aggregated. Semi-additive (balances) can be aggregated *over some dimensions* but not others — you have to encode that in your aggregate definition.

For non-additive measures (ratios, averages, distinct counts), you pre-aggregate the *components* and compute the ratio at query time:

```sql
-- DON'T pre-aggregate avg(price)
-- DO pre-aggregate sum(amount) and sum(quantity)
-- Compute avg at query time: sum(amount) / sum(quantity)
```

The classic trap: `COUNT(DISTINCT customer_id)` cannot be aggregated. Sum-of-distinct ≠ distinct-of-sum. You either accept per-time-period distinct counts (which don't roll up to year-level), or you store an approximate sketch (HyperLogLog) per row that *can* be merged.

## Refresh strategy

Aggregates lag the base fact. Decide:

- **Full rebuild on every load** — simple, slow as the table grows.
- **Incremental — append yesterday's aggregate row** — fast, requires careful handling of late-arriving data.
- **Materialized views** (warehouse-native) — the warehouse handles refresh. Lock-in to that vendor's idea of "view refresh."

For most cases, dbt's `incremental` materialization handles this:

```sql
{{ config(materialized='incremental', unique_key=['order_date_sk','store_sk']) }}

SELECT ...
FROM {{ ref('fact_orders') }}
{% if is_incremental() %}
  WHERE order_date_sk > (SELECT MAX(order_date_sk) FROM {{ this }})
{% endif %}
```

## Common pitfalls

- Pre-aggregating before measuring. The base query was fine; you added complexity for nothing.
- Aggregating non-additive measures and silently producing wrong rollups. Test every aggregate by comparing aggregate-table sum to base-table sum.
- Aggregate table that's stale and dashboards keep showing yesterday's numbers. Always include the aggregate's `last_loaded_at` somewhere visible.
- Building one mega-aggregate (every dimension combination) instead of a few targeted ones. The mega version often isn't faster than the base.

## What's next

The layer between models and consumers: metrics layers and semantic models.

→ [06-metrics-and-semantic-layer.md](06-metrics-and-semantic-layer.md)
