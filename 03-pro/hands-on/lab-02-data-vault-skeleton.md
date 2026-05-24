# Lab 2 — Build a Data Vault skeleton on the Pebble data

**Goal:** Take the same retail source and build the three core Vault structures (hub, link, satellite) — then query history through the satellite without UPDATE or DELETE.

**Time:** ~50 min.

**You'll practice:** hash-key generation, insert-only loading, satellite history with `hash_diff`, and feeling the friction that justifies an information-mart layer.

**Prereq:** Beginner and amateur tiers. `raw.customers`, `raw.orders` loaded.

---

## Step 1 — Hash function setup

DuckDB's `hash` returns a 64-bit unsigned int. We'll cast to BIGINT for stability.

Quick sanity check:

```sql
SELECT hash('C100')::BIGINT AS customer_hk;
```

Same input → same output, always. That's what makes hash keys reproducible.

## Step 2 — Hub for customers

```sql
CREATE SCHEMA IF NOT EXISTS vault;

CREATE OR REPLACE TABLE vault.hub_customer AS
SELECT DISTINCT
  hash(customer_id)::BIGINT AS customer_hk,
  customer_id               AS customer_bk,
  CURRENT_TIMESTAMP         AS load_ts,
  'pebble_oltp'             AS record_source
FROM raw.customers;
```

Inspect:

```sql
SELECT * FROM vault.hub_customer ORDER BY customer_bk LIMIT 5;
```

Each customer appears once. The hub holds *unique business keys* across all time.

## Step 3 — Hub for orders

```sql
CREATE OR REPLACE TABLE vault.hub_order AS
SELECT DISTINCT
  hash(order_id)::BIGINT  AS order_hk,
  order_id                AS order_bk,
  CURRENT_TIMESTAMP       AS load_ts,
  'pebble_oltp'           AS record_source
FROM raw.orders;
```

## Step 4 — Link between order and customer

The relationship "this order belongs to this customer."

```sql
CREATE OR REPLACE TABLE vault.link_order_customer AS
SELECT DISTINCT
  hash(o.order_id || '|' || o.customer_id)::BIGINT AS link_hk,
  hash(o.order_id)::BIGINT                          AS order_hk,
  hash(o.customer_id)::BIGINT                       AS customer_hk,
  CURRENT_TIMESTAMP                                 AS load_ts,
  'pebble_oltp'                                     AS record_source
FROM raw.orders o;
```

The link is insert-once: re-running this load with the same orders produces the same rows (because we're using DISTINCT). In production, the loader checks "does this link_hk already exist" before inserting.

## Step 5 — Satellite for customer attributes

```sql
CREATE OR REPLACE TABLE vault.sat_customer AS
SELECT
  hash(customer_id)::BIGINT AS customer_hk,
  CURRENT_TIMESTAMP         AS load_ts,
  hash(email || '|' || country)::BIGINT AS hash_diff,
  email,
  first_name,
  last_name,
  country,
  'pebble_oltp'             AS record_source
FROM raw.customers;
```

The `hash_diff` is a hash of every tracked descriptive column. On subsequent loads, the loader compares incoming `hash_diff` to the most recent satellite row for that customer — if equal, no insert; if different, insert.

## Step 6 — Simulate a change and load again

Update Ada's country in the source:

```sql
UPDATE raw.customers SET country = 'US' WHERE customer_id = 'C100';
```

Simulate a second satellite load (in real life, this is the loader running tomorrow):

```sql
INSERT INTO vault.sat_customer
SELECT
  hash(c.customer_id)::BIGINT,
  CURRENT_TIMESTAMP + INTERVAL '1 day' AS load_ts,
  hash(c.email || '|' || c.country)::BIGINT  AS hash_diff,
  c.email, c.first_name, c.last_name, c.country, 'pebble_oltp'
FROM raw.customers c
LEFT JOIN (
  -- latest sat row per customer
  SELECT customer_hk, hash_diff,
         ROW_NUMBER() OVER (PARTITION BY customer_hk ORDER BY load_ts DESC) AS rn
  FROM vault.sat_customer
) latest
  ON hash(c.customer_id)::BIGINT = latest.customer_hk
 AND latest.rn = 1
WHERE latest.hash_diff IS NULL                                       -- new customer
   OR latest.hash_diff <> hash(c.email || '|' || c.country)::BIGINT;  -- changed customer
```

Inspect Ada's satellite history:

```sql
SELECT customer_hk, load_ts, country
FROM vault.sat_customer
WHERE customer_hk = hash('C100')::BIGINT
ORDER BY load_ts;
```

Two rows for Ada: UK on the first load, US on the second. No UPDATE, no DELETE.

## Step 7 — Query "current customer state" through the Vault

```sql
SELECT
  h.customer_bk,
  s.country,
  s.email,
  s.load_ts
FROM vault.hub_customer h
JOIN (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY customer_hk ORDER BY load_ts DESC) AS rn
  FROM vault.sat_customer
) s
  ON h.customer_hk = s.customer_hk
WHERE s.rn = 1;
```

Five lines for "give me current customer state" — already painful. **This is why Vault demands an information-mart layer.** No analyst wants to write that JOIN-to-latest pattern dozens of times a day.

## Step 8 — Build a star information mart on top

```sql
CREATE SCHEMA IF NOT EXISTS info_marts;

CREATE OR REPLACE TABLE info_marts.dim_customer AS
SELECT
  h.customer_hk,
  h.customer_bk AS customer_id,
  s.email, s.first_name, s.last_name, s.country
FROM vault.hub_customer h
JOIN (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY customer_hk ORDER BY load_ts DESC) AS rn
  FROM vault.sat_customer
) s
  ON h.customer_hk = s.customer_hk
WHERE s.rn = 1;
```

Now analysts query `info_marts.dim_customer` and never see the Vault. They get the speed of a star, and you keep the audit and replayability of the Vault.

## Break it on purpose

Try inserting the same satellite row twice without `hash_diff` discrimination:

```sql
INSERT INTO vault.sat_customer
SELECT customer_hk, CURRENT_TIMESTAMP + INTERVAL '2 day', hash_diff, email, first_name, last_name, country, record_source
FROM vault.sat_customer WHERE customer_hk = hash('C100')::BIGINT;
```

Now Ada has three satellite rows where only two have unique `hash_diff`. The third is a duplicate that wastes storage and confuses point-in-time queries. **The `hash_diff` check is what stops this — always include it in the loader.**

Clean up by dropping and rebuilding `vault.sat_customer`.

## Checkpoint

1. Why is the hub insert-distinct but the satellite append-on-change?
2. What does `hash_diff` solve that a "just compare every column" approach doesn't?
3. Sketch the loader steps for adding a new attribute (say, `phone_number`) to the customer satellite. Would you add a column or a second satellite?
4. The information mart was a star. What would change if you wanted to expose SCD Type 2 history through the mart instead of just current state?

→ Next: [lab-03-collapse-to-obt.md](lab-03-collapse-to-obt.md)
