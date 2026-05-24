# Cheatsheet

Grouped by intent. The thing you reach for when you forget the exact pattern.

## Pick a modelling style

| Situation | Use |
|---|---|
| Analytics on a single business process, fewer than ~20 dimensions | Star schema (Kimball) |
| Dimensions have very high cardinality and storage matters | Snowflake schema |
| Many source systems, history-of-everything, regulatory audit | Data Vault 2.0 |
| Single team, columnar warehouse, fewer than ~50 columns | One Big Table (OBT) |
| OLTP application backing a website | Normalized 3NF |

## Name things

```
fact_<process>            fact_orders, fact_page_views
dim_<entity>              dim_customer, dim_product, dim_date
bridge_<a>_<b>            bridge_customer_account
stg_<source>__<table>     stg_shopify__orders   (dbt convention)
```

Surrogate keys always end in `_sk`. Natural keys end in `_id` or `_nk`.

## Grain — declare it before you write SQL

```
The grain of fact_orders is one row per order line item.
The grain of fact_page_views is one row per (user, page, second).
```

If you can't say it in one sentence, the model is wrong.

## Star schema skeleton

```sql
CREATE TABLE dim_customer (
  customer_sk   BIGINT PRIMARY KEY,
  customer_id   VARCHAR,            -- natural key from source
  email         VARCHAR,
  country       VARCHAR,
  signup_date   DATE
);

CREATE TABLE fact_orders (
  order_sk      BIGINT PRIMARY KEY,
  order_date_sk INTEGER REFERENCES dim_date(date_sk),
  customer_sk   BIGINT  REFERENCES dim_customer(customer_sk),
  product_sk    BIGINT  REFERENCES dim_product(product_sk),
  quantity      INTEGER,
  amount_usd    DECIMAL(12,2)
);
```

## SCD types — pick one per dimension column

| Type | Behavior | Use when |
|---|---|---|
| 0 | Never changes | Birth date, country of origin |
| 1 | Overwrite, no history | Typos, misspellings |
| 2 | New row, valid_from/valid_to/is_current | You need to report "as it was then" |
| 3 | Add a `previous_<col>` column | Only the prior value matters |
| 6 | Type 1 + Type 2 hybrid | You want both current and historical views |

## SCD Type 2 row shape

```
customer_sk | customer_id | country | valid_from | valid_to   | is_current
1           | C100        | US      | 2024-01-01 | 2024-06-15 | false
2           | C100        | UK      | 2024-06-15 | 9999-12-31 | true
```

## Date dimension — always pre-built

```sql
CREATE TABLE dim_date (
  date_sk      INTEGER PRIMARY KEY,   -- YYYYMMDD
  date         DATE,
  day_of_week  VARCHAR,
  month        INTEGER,
  quarter      INTEGER,
  year         INTEGER,
  is_weekend   BOOLEAN,
  fiscal_year  INTEGER
);
```

Build it once, 10 years forward and back. Never compute date parts at query time.

## Snowflake your dimension when

- Dimension has > 10M rows AND a sub-attribute repeats heavily (e.g. `country` on `dim_customer`).
- You need to maintain a hierarchy in one place (product → category → department).
- Storage cost > query cost in your warehouse (rarely true in columnar).

Otherwise: keep it flat (star).

## Data Vault skeleton

```
hub_customer       (customer_hk, customer_id, load_ts, source)
sat_customer       (customer_hk, load_ts, email, country, ...)
link_order_customer (link_hk, order_hk, customer_hk, load_ts)
```

Everything is insert-only. History is free.

## dbt project layout

```
models/
  staging/      stg_<source>__<table>.sql   (1:1 with source, light cleaning)
  intermediate/ int_<thing>.sql              (reusable shaping)
  marts/        fact_<x>.sql, dim_<x>.sql    (the warehouse)
```

## Recovery — common mid-build problems

| Symptom | Fix |
|---|---|
| Fact row count exploded after join | Forgot to dedupe a dimension, or grain is wrong |
| Aggregates don't tie to source | Late-arriving fact, or SCD Type 2 join missing date filter |
| Duplicate customers in dim | Natural key isn't actually unique — add source system to it |
| Slow star query | Missing date dimension filter; warehouse can't prune |

## Day-to-day SQL idioms

```sql
-- Join fact to current SCD2 dim
SELECT f.*, d.country
FROM fact_orders f
JOIN dim_customer d
  ON f.customer_sk = d.customer_sk
WHERE d.is_current;

-- Join fact to historical SCD2 dim (point-in-time)
SELECT f.*, d.country
FROM fact_orders f
JOIN dim_customer d
  ON f.customer_id = d.customer_id
 AND f.order_date BETWEEN d.valid_from AND d.valid_to;
```
