# 3. Slowly Changing Dimensions (SCD)

## The one-sentence answer

When a dimension attribute changes (a customer moves country, a product is recategorized), an SCD type decides whether you overwrite history, keep it, or both — Type 2 is the one to know.

## The types, in order

### Type 0 — never change

The attribute is locked at insert time. Use for things like `birth_date`, `country_of_origin`, `original_signup_channel`. If the source system somehow updates it, you ignore the update.

### Type 1 — overwrite, no history

The most common type. You change the row in place; history is lost. Use for corrections (fixing a typo, normalizing capitalization). Use when nobody will ever ask "what was this column on this row last quarter?"

```sql
UPDATE dim_customer
SET email = 'ada.lovelace@example.com'
WHERE customer_id = 'C100';
```

### Type 2 — new row, preserve history

The big one. When the attribute changes, you insert a new row with a new surrogate key, mark the old row as no longer current, and stamp valid-from / valid-to dates.

```
customer_sk | customer_id | country | valid_from | valid_to   | is_current
1           | C100        | US      | 2023-01-12 | 2024-06-15 | false
2           | C100        | UK      | 2024-06-15 | 9999-12-31 | true
```

Why this matters: facts loaded *before* Ada moved point at `customer_sk = 1` (US). Facts loaded *after* point at `customer_sk = 2` (UK). A report grouping revenue by country gets the right answer for any time period.

The downside: dimensions grow over time (more rows per customer), and your queries need to know whether they want "current" or "as-it-was" semantics.

### Type 3 — add a prior-value column

Keep only the previous value. Cheap, lossy.

```sql
ALTER TABLE dim_customer ADD COLUMN previous_country VARCHAR;
UPDATE dim_customer SET previous_country = country, country = 'UK' WHERE ...;
```

Use only when one historical step is enough. Rarely the right choice.

### Type 6 — Type 1 + Type 2 combined

A row carries both the current value (Type 1, overwritten everywhere) and the historical value (Type 2, frozen per row).

```
customer_sk | customer_id | country_at_event | current_country | valid_from | valid_to   | is_current
1           | C100        | US               | UK              | 2023-01-12 | 2024-06-15 | false
2           | C100        | UK               | UK              | 2024-06-15 | 9999-12-31 | true
```

Reports that want "as it was" use `country_at_event`. Reports that want "as it is now" use `current_country`. Both are right.

## Per-column, not per-table

A single dimension can use different SCD types for different columns. `dim_customer` might have:

- `birth_date` — Type 0
- `email` — Type 1 (overwrite typos)
- `country` — Type 2 (history matters for revenue attribution)
- `marketing_segment` — Type 6 (both current and historical reporting)

Decide column-by-column based on whether history matters for *that column*.

## Querying SCD Type 2

Two semantics. Pick deliberately.

**Current-only** — most reports:

```sql
SELECT ...
FROM fact_orders f
JOIN dim_customer d ON f.customer_sk = d.customer_sk
WHERE d.is_current;
```

But wait — if your fact's `customer_sk` was assigned based on the dimension version *at the time of load*, you should not filter on `is_current`. The fact already points at the correct historical row.

**Point-in-time** — historical, as-it-was-then:

```sql
SELECT ...
FROM fact_orders f
JOIN dim_customer d
  ON f.customer_id = d.customer_id          -- join on natural key
 AND f.order_date BETWEEN d.valid_from AND d.valid_to;
```

This is the usual shape when the fact stores only the natural key and you resolve the dimension version at query time.

Which to use depends on a question you have to answer for every fact: **does the fact store the surrogate key at load time (and so freeze the dimension version), or does it store the natural key (and resolve later)?** The first is faster but more rigid. The second is more flexible but every query carries a date-range join.

## Common pitfalls

- Applying Type 2 to every column "just in case." Dimensions bloat. Pick deliberately.
- Filtering on `is_current` when the fact already points at a frozen historical row. Now you're filtering out the rows you meant to count.
- Forgetting that Type 2 changes the fact-loading process. Loaders must look up the *current* surrogate key at fact load time, or join on natural key + date.
- `valid_to = 9999-12-31` is the convention for "still current." Don't use NULL — it makes BETWEEN queries silently wrong.

## What's next

When a star schema is too denormalized: snowflake variants and when to use them.

→ [04-snowflake-vs-star.md](04-snowflake-vs-star.md)
