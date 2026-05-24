# 5. Surrogate keys and bridge tables

## The one-sentence answer

Surrogate keys decouple the warehouse from source-system identifiers; bridge tables resolve many-to-many relationships that the rest of the model can't express.

## Surrogate keys — three ways to generate them

### `ROW_NUMBER()` — fine for small dims, rebuilt each load

```sql
CREATE OR REPLACE TABLE dim_customer AS
SELECT
  ROW_NUMBER() OVER (ORDER BY customer_id) AS customer_sk,
  customer_id,
  ...
FROM staging.stg_customers;
```

Drawback: surrogate keys are not stable across loads. Customer C100 might be `customer_sk = 1` today and `customer_sk = 7` tomorrow if a new customer with an earlier ID arrives. That breaks any fact that froze the SK at load time.

Acceptable when: dimension is rebuilt fresh every run *and* facts are also rebuilt fresh, joining on natural key during the rebuild.

### Incremental insert — stable across loads

```sql
INSERT INTO dim_customer (customer_sk, customer_id, ...)
SELECT
  (SELECT COALESCE(MAX(customer_sk),0) FROM dim_customer) + ROW_NUMBER() OVER (...),
  s.customer_id,
  ...
FROM staging.stg_customers s
LEFT JOIN dim_customer d ON s.customer_id = d.customer_id
WHERE d.customer_id IS NULL;  -- only insert new ones
```

New rows get new SKs; existing rows keep their SKs forever. This is what most production warehouses do.

### Hash-based — stable, parallelizable, no central counter

```sql
SELECT
  hash(customer_id) AS customer_sk,
  customer_id,
  ...
FROM staging.stg_customers;
```

The "key" is a deterministic hash of the natural key. Same input → same hash, always. No coordination needed.

Drawback: hashes are 64- or 128-bit integers, not small. Joins are slightly slower. Some tools choke on huge integers.

Common in Data Vault (where it's mandatory) and in modern dbt pipelines using `{{ dbt_utils.generate_surrogate_key() }}`.

## Why surrogate keys exist at all

Two reasons that compound:

1. **Decoupling from source.** When the OLTP team renames `customer_id` to `customer_uuid` or changes its format from string to integer, your warehouse keeps working. The dimension absorbs the change; facts continue using the same surrogate.

2. **SCD Type 2 needs them.** You cannot have multiple historical versions of customer C100 if `customer_id` is the primary key. Surrogate key is what lets you store both Ada-as-US and Ada-as-UK as distinct rows.

Use the natural key as a non-unique attribute on the dimension, not as the join key.

## Bridge tables — the many-to-many case

The fact-to-dimension relationship is usually many-to-one. A fact row is one event with one customer, one product, one store. When that breaks, you need a bridge.

### Example: a sale credited to multiple salespeople

```
fact_sales (
  sale_sk            BIGINT,
  ...
  sale_group_sk      BIGINT       -- groups the salespeople for this sale
)

bridge_sale_salesperson (
  sale_group_sk      BIGINT,
  salesperson_sk     BIGINT,
  allocation_pct     DECIMAL(5,2)  -- 60.00 / 40.00 split etc.
)

dim_salesperson (
  salesperson_sk     BIGINT,
  ...
)
```

`sale_group_sk = 1` might map to (Alice 60%, Bob 40%). `sale_group_sk = 2` might map to (Alice 100%). The bridge table represents the **group**, not the relationship row-by-row to the fact.

Why a group, not direct rows? Because if you put the bridge directly between fact and dim, a fact-dim join inflates rows. The group key keeps the fact at its original grain.

### Query patterns with a bridge

```sql
-- Salesperson-attributed revenue
SELECT
  d.salesperson_name,
  SUM(f.amount * b.allocation_pct / 100) AS attributed_revenue
FROM fact_sales f
JOIN bridge_sale_salesperson b ON f.sale_group_sk = b.sale_group_sk
JOIN dim_salesperson d         ON b.salesperson_sk = d.salesperson_sk
GROUP BY d.salesperson_name;
```

The `b.allocation_pct / 100` is what stops over-counting. Without it, a $100 sale with two salespeople shows as $200 of attributed revenue.

### Other places bridges show up

- **Patient → diagnoses** (one patient has multiple diagnoses).
- **Customer → bank accounts** (one customer has many accounts, one account has many holders).
- **Product → tags** (one product has multiple tags).

Anywhere a single row needs to relate to multiple dimension members.

## Common pitfalls

- Treating natural keys as join keys. The day the source system re-numbers, the warehouse goes down.
- Bridge tables without an allocation column. The aggregation will silently triple-count.
- Storing the bridge directly between fact and dim instead of via a group key. Inflates fact grain on every query.
- Using `ROW_NUMBER()`-generated SKs in production with incremental fact loads. The SKs shift between runs and the facts point at the wrong dimension rows.

## What's next

The labs. You'll build SCD Type 2 by hand, compare star vs snowflake on the same data, and build a bridge table for a realistic many-to-many.

→ [hands-on/lab-01-scd2-by-hand.md](hands-on/lab-01-scd2-by-hand.md)
