# 5. Star schema basics

## The one-sentence answer

A star schema is one fact table holding numeric measures and foreign keys, joined to several dimension tables holding descriptive attributes — and the first thing you write down is the grain.

## Start with the grain

Before any SQL, write one sentence:

```
The grain of fact_orders is one row per order line item.
```

If you can't write this in one sentence, the model is wrong. The grain decides everything: how many rows the fact will have, what counts as a duplicate, whether a join will inflate counts.

Examples of good grain statements:

- `fact_page_views`: one row per (session, page, second).
- `fact_inventory_snapshot`: one row per (store, product, day).
- `fact_subscriptions`: one row per subscription per billing cycle.

## The fact table

A fact row has three kinds of columns:

```sql
CREATE TABLE fact_orders (
  -- (1) Foreign keys to dimensions
  order_date_sk INTEGER REFERENCES dim_date(date_sk),
  customer_sk   BIGINT  REFERENCES dim_customer(customer_sk),
  product_sk    BIGINT  REFERENCES dim_product(product_sk),
  store_sk      BIGINT  REFERENCES dim_store(store_sk),

  -- (2) Measures (numeric, additive whenever possible)
  quantity      INTEGER,
  unit_price    DECIMAL(10,2),
  line_amount   DECIMAL(12,2),

  -- (3) Degenerate dimensions (identifiers with no extra attributes)
  order_id      VARCHAR,
  order_item_id VARCHAR
);
```

Notice what's **not** here: customer email, product name, store city. Those live in the dimensions. The fact holds *links to* context, not the context itself.

## The dimension table

A dimension row has:

```sql
CREATE TABLE dim_customer (
  customer_sk  BIGINT PRIMARY KEY,    -- surrogate key
  customer_id  VARCHAR,                -- natural key from source
  email        VARCHAR,
  first_name   VARCHAR,
  last_name    VARCHAR,
  country      VARCHAR,
  signup_date  DATE
);
```

**Surrogate key (`_sk`)** is a meaningless integer assigned by the warehouse. Always there. It lets you change source systems without breaking your stars, and it handles SCD Type 2 (next tier).

**Natural key** is what the source system calls the customer. Keep it for traceability, but don't join on it.

## The date dimension is always pre-built

This is the rule that catches everyone:

```sql
-- DON'T do this in queries:
WHERE EXTRACT(month FROM order_ts) = 3

-- DO this:
JOIN dim_date dd ON f.order_date_sk = dd.date_sk
WHERE dd.month = 3 AND dd.year = 2024
```

Why: pre-computing date attributes means the warehouse can prune by partition, you get fiscal years and is-weekend flags for free, and your queries read like English.

The sample-project's `dim_date` is generated once, covering 2022–2025, in [sql/marts/dim_date.sql](../sample-project/sql/marts/dim_date.sql).

## Putting it together

Run the sample-project (if you haven't already):

```powershell
cd ..\sample-project
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

Now ask a question the star is built for:

```sql
SELECT
  dd.year, dd.month_name,
  SUM(f.line_amount_usd) AS revenue
FROM marts.fact_orders f
JOIN marts.dim_date dd     ON f.order_date_sk = dd.date_sk
JOIN marts.dim_store ds    ON f.store_sk      = ds.store_sk
WHERE ds.country = 'US'
GROUP BY 1, 2
ORDER BY dd.year, MIN(dd.month);
```

One fact, two dimensions, one filter, one aggregate. That's the shape of nearly every analytical query against a well-built warehouse.

## Common pitfalls

- Forgetting to declare grain. Everything else cascades from there.
- Putting descriptive attributes on the fact table to "save a join." You always regret this; one new attribute and every fact row needs rewriting.
- Using natural keys as foreign keys. When the source system changes its keying scheme (and it will), the whole warehouse breaks.
- Skipping `dim_date`. Without it, every analyst is parsing dates in WHERE clauses, every query is slower, and your fiscal-year logic gets re-implemented five different ways.

## What's next

You've read the theory. Time to build. The next three labs walk you through modelling Pebble & Co from scratch.

→ [hands-on/lab-01-model-from-csvs.md](hands-on/lab-01-model-from-csvs.md)
