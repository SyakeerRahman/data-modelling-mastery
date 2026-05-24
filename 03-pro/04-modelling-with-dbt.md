# 4. Modelling for the modern stack (dbt)

## The one-sentence answer

dbt didn't invent any modelling concepts but it made the project layout, testing, and dependency graph for warehouse models so standard that you can drop into any modern data team and recognize the shape immediately.

## The folder convention

```
models/
├── staging/
│   ├── stg_shopify__orders.sql
│   ├── stg_shopify__customers.sql
│   └── stg_stripe__charges.sql
├── intermediate/
│   ├── int_orders_with_revenue.sql
│   └── int_customer_first_order.sql
└── marts/
    ├── core/
    │   ├── dim_customer.sql
    │   ├── dim_product.sql
    │   ├── dim_date.sql
    │   └── fact_orders.sql
    └── finance/
        ├── fact_invoices.sql
        └── dim_account.sql
```

Three layers. The names matter. The convention:

- **Staging (`stg_<source>__<table>.sql`)** — 1:1 with source tables, light cleaning only (rename columns, cast types, lowercase strings). One file per source table. Never joins.
- **Intermediate (`int_<thing>.sql`)** — reusable building blocks. Joins, deduplication, business-logic helpers. Always feeds into marts; never queried directly by users.
- **Marts (`fact_*`, `dim_*`)** — the warehouse. Star schemas. What dashboards point at.

Why the convention is sticky: it makes dependencies obvious. You read a `fact_orders.sql` model and see it pulls from `int_orders_with_revenue` which pulls from `stg_shopify__orders`. You can trace any column back to its source in three hops.

## `ref()` and the DAG

dbt builds a dependency graph from `{{ ref('model_name') }}` calls:

```sql
-- models/marts/core/fact_orders.sql
SELECT
  o.order_id,
  c.customer_sk,
  ...
FROM {{ ref('int_orders_with_revenue') }} o
JOIN {{ ref('dim_customer') }} c ON o.customer_id = c.customer_id
```

The DAG tells dbt the build order. Tests, snapshots, and docs all key off the same graph. This is the actual win of dbt: not the templating, but the dependency graph.

## Tests are part of the model

```yaml
# models/marts/core/schema.yml
models:
  - name: dim_customer
    columns:
      - name: customer_sk
        tests:
          - unique
          - not_null
      - name: customer_id
        tests:
          - unique
          - not_null
  - name: fact_orders
    columns:
      - name: order_line_sk
        tests:
          - unique
          - not_null
      - name: customer_sk
        tests:
          - relationships:
              to: ref('dim_customer')
              field: customer_sk
```

`unique`, `not_null`, `relationships`, `accepted_values` — these are first-class. A `fact_orders.customer_sk` that doesn't exist in `dim_customer` fails the build. **Modelling decisions enforce themselves.**

## Snapshots — SCD Type 2, for you

```sql
{% snapshot customer_snapshot %}
{{
  config(
    target_schema='snapshots',
    unique_key='customer_id',
    strategy='check',
    check_cols=['email', 'country', 'segment'],
  )
}}
SELECT * FROM {{ source('shopify', 'customers') }}
{% endsnapshot %}
```

dbt runs this on every job. When a tracked column changes, it inserts a new row with `dbt_valid_from` and `dbt_valid_to`. That's SCD Type 2 with zero hand-rolled SQL.

## Surrogate keys, the dbt way

```sql
SELECT
  {{ dbt_utils.generate_surrogate_key(['customer_id', 'source_system']) }} AS customer_sk,
  customer_id,
  ...
FROM {{ ref('stg_customers') }}
```

`generate_surrogate_key` is a hash of the listed columns. Deterministic, parallelizable, no central counter. Same input → same SK forever, even across machines and runs.

## What dbt doesn't do

- It does not orchestrate. Use Airflow, Dagster, Prefect, or dbt Cloud for scheduling.
- It does not query data faster. It just runs your SQL in your warehouse.
- It does not make a bad model good. A fact table without a clear grain is still a fact table without a clear grain, even with `{{ ref() }}` and tests.

## Modelling implications

Some patterns that became dominant *because* of dbt:

1. **Staging-intermediate-marts is the default layout.** Even in non-dbt projects, people use it.
2. **One model = one file.** No giant scripts with twelve CREATE TABLEs.
3. **Tests live next to models.** The model and its contract are versioned together.
4. **Snapshots replaced most hand-rolled SCD Type 2 code.** Hand-rolling is now a smell — you only do it when the snapshot strategy can't handle your case (rare).

## Common pitfalls

- Querying staging models directly from BI tools. They aren't the warehouse — they're internal scaffolding. Point BI at marts.
- Skipping intermediate models and putting all the logic in mart models. Marts become unreadable; reuse becomes copy-paste.
- Tests that only test marts, not staging. A staging-layer bug propagates everywhere. Test at every layer.
- Treating `dbt_utils.generate_surrogate_key` as "the model is done." It's a tool, not a methodology. You still have to design the dimension correctly.

## What's next

Aggregate tables and when to pre-compute summaries.

→ [05-aggregates-and-rollups.md](05-aggregates-and-rollups.md)
