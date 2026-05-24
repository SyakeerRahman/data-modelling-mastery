# Lab 1 — Build the Pebble star as a dbt project

**Goal:** Rebuild the sample-project's staging → marts pipeline as a dbt project — with `ref()`, schema tests, snapshots, and surrogate keys done the dbt way.

**Time:** ~60 min.

**You'll practice:** dbt project layout, source declarations, ref() chains, schema tests, snapshots for SCD Type 2.

**Prereq:** Beginner and amateur tiers complete. dbt-duckdb installed.

---

## Step 1 — Set up a dbt project inside sample-project

```powershell
cd sample-project
pip install dbt-duckdb==1.9.0
dbt init pebble_dbt
```

When dbt asks which adapter, choose `duckdb`. When it asks for the database path, point at `warehouse.duckdb` (relative to the dbt project root).

Your `~/.dbt/profiles.yml` should end up looking like:

```yaml
pebble_dbt:
  outputs:
    dev:
      type: duckdb
      path: ../warehouse.duckdb
      threads: 4
  target: dev
```

## Step 2 — Declare sources

```yaml
# pebble_dbt/models/sources.yml
version: 2

sources:
  - name: raw
    schema: raw
    tables:
      - name: customers
      - name: products
      - name: stores
      - name: orders
      - name: order_items
```

This is how dbt knows where raw lives. Now `{{ source('raw', 'customers') }}` resolves to `raw.customers`.

## Step 3 — Staging models

Create `models/staging/stg_customers.sql`:

```sql
SELECT
  customer_id,
  LOWER(TRIM(email))       AS email,
  TRIM(first_name)         AS first_name,
  TRIM(last_name)          AS last_name,
  UPPER(country)           AS country,
  CAST(signup_date AS DATE) AS signup_date
FROM {{ source('raw', 'customers') }}
```

Repeat for `stg_products`, `stg_stores`, `stg_orders`, `stg_order_items`. (Same content as the SQL files in [sample-project/sql/staging/](../../sample-project/sql/staging/).)

Add tests:

```yaml
# pebble_dbt/models/staging/schema.yml
version: 2

models:
  - name: stg_customers
    columns:
      - name: customer_id
        tests: [unique, not_null]
      - name: email
        tests: [not_null]
  - name: stg_orders
    columns:
      - name: order_id
        tests: [unique, not_null]
      - name: customer_id
        tests:
          - relationships:
              to: ref('stg_customers')
              field: customer_id
```

Run them:

```bash
dbt build --select staging
```

## Step 4 — Mart models with `generate_surrogate_key`

Install dbt-utils:

```yaml
# pebble_dbt/packages.yml
packages:
  - package: dbt-labs/dbt_utils
    version: 1.3.0
```

```bash
dbt deps
```

Create `models/marts/dim_customer.sql`:

```sql
SELECT
  {{ dbt_utils.generate_surrogate_key(['customer_id']) }} AS customer_sk,
  customer_id,
  email,
  first_name,
  last_name,
  first_name || ' ' || last_name AS full_name,
  country,
  signup_date
FROM {{ ref('stg_customers') }}
```

Notice: no `ROW_NUMBER()`. The surrogate key is a deterministic hash. Run it twice, get the same SKs. Add a new customer, only the new row has a new SK.

Build the rest of the dimensions and `fact_orders` the same way (use `{{ ref(...) }}` to chain them).

## Step 5 — A snapshot for SCD Type 2

```sql
-- pebble_dbt/snapshots/customer_snapshot.sql
{% snapshot customer_snapshot %}
{{
  config(
    target_schema='snapshots',
    unique_key='customer_id',
    strategy='check',
    check_cols=['email', 'country'],
  )
}}
SELECT * FROM {{ source('raw', 'customers') }}
{% endsnapshot %}
```

Run it:

```bash
dbt snapshot
```

First run: inserts initial rows with `dbt_valid_from` and `dbt_valid_to = NULL`.

## Step 6 — Simulate a change, re-snapshot

In DuckDB, update Ada's country:

```sql
UPDATE raw.customers SET country = 'US' WHERE customer_id = 'C100';
```

Run the snapshot again:

```bash
dbt snapshot
```

Query the snapshot:

```sql
SELECT customer_id, country, dbt_valid_from, dbt_valid_to
FROM snapshots.customer_snapshot
WHERE customer_id = 'C100';
```

Two rows. UK era expired; US era current. **You just got SCD Type 2 without writing any expire-and-insert SQL.** That's the dbt difference.

## Step 7 — Build the DAG and inspect it

```bash
dbt build
dbt docs generate
dbt docs serve
```

Open the browser. The lineage graph shows: sources → staging → marts. Click any model to see its description, columns, tests, and the SQL.

## Break it on purpose

Add a test that's bound to fail:

```yaml
- name: dim_customer
  columns:
    - name: country
      tests:
        - accepted_values:
            values: ['US']    # we know UK and FI exist too
```

```bash
dbt test --select dim_customer
```

dbt fails, names the failing test, and tells you which rows broke it. Failing tests block downstream model runs. This is the dbt difference in safety.

Restore the test (`values: ['US', 'UK', 'FI']`).

## Checkpoint

1. What does `{{ ref('stg_customers') }}` give you that a hard-coded `staging.stg_customers` doesn't?
2. Why is `dbt_utils.generate_surrogate_key()` preferred over `ROW_NUMBER()` for surrogate keys?
3. The snapshot caught a change to `country` but ignored a change to `last_name`. Why? How would you change it to track all attributes?
4. A teammate adds a new mart model that references a staging model you're about to refactor. How does the DAG help you understand the blast radius?

→ Next: [lab-02-data-vault-skeleton.md](lab-02-data-vault-skeleton.md)
