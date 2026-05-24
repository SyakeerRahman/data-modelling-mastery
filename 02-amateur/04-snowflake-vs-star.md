# 4. Snowflake schema vs star

## The one-sentence answer

A snowflake schema is a star where some dimensions are themselves normalized into multiple tables — used sparingly, for specific reasons, not as a default.

## The picture

**Star** — every dimension is a single flat table:

```
                   fact_orders
                       │
       ┌───────────┬───┴───┬───────────┐
       │           │       │           │
  dim_date  dim_customer  dim_product  dim_store
                          (category,
                           department flat
                           on the row)
```

**Snowflake** — some dimensions are split into outriggers:

```
                   fact_orders
                       │
       ┌───────────┬───┴───┬───────────┐
       │           │       │           │
  dim_date  dim_customer  dim_product  dim_store
                              │
                         dim_category
                              │
                       dim_department
```

`dim_product.category_sk` references `dim_category`. `dim_category.department_sk` references `dim_department`. The product hierarchy is normalized.

## When to snowflake — three legitimate reasons

### 1. The sub-attribute is itself queried with its own attributes

If `dim_category` has attributes nobody cares about at the product level (e.g. `category_manager`, `category_introduced_year`, `merchandising_notes`), it earns its own table.

### 2. Very large dimensions with a repeated sub-attribute

`dim_customer` with 100M rows. Every customer has a `country`. Country also has attributes (currency, region, timezone). Storing all country attributes on every customer row wastes ~200 bytes × 100M = 20 GB. Snowflaking saves it.

But: in a columnar warehouse, repeated values compress almost to free. So this case is rarer than you think. Measure before you optimize.

### 3. Maintaining a hierarchy in one place

Product → category → department. If you flatten it onto every product row, then when "Home" becomes "Living" you change 5,000 product rows. If you snowflake, you change one row in `dim_department`.

Some warehouses handle this with Type 2 on the flat dimension instead. Either works; the snowflake is more normalized but more joins.

## When NOT to snowflake

Most of the time. Specifically:

- The sub-attribute has no attributes of its own. `dim_customer.country = 'UK'` doesn't need a `dim_country` if all you need is the string.
- Your warehouse is columnar (Snowflake, BigQuery, Redshift, DuckDB). Storage is cheap; joins are not free.
- Your users write the SQL. Flat dims are easier to query and harder to get wrong.
- Your dimension is small (< 10M rows) — the savings are negligible.

The default in modern warehouses is **star, not snowflake**. Snowflake when you have a specific reason from the list above.

## A note on the Snowflake the warehouse

Yes, the data warehouse product is named after the schema. They are not the same thing. You can build a star schema, a snowflake schema, OBT, or Data Vault inside the Snowflake warehouse. The product name is a play on the schema shape; the schema shape predates the product by decades.

## Common pitfalls

- Snowflaking by default "because it's more normalized." More normalized is not better here. You're in a warehouse; denormalization is the point.
- Snowflaking only one level deep when the data goes deeper. Either commit to the hierarchy (department → category → product) or flatten the whole thing.
- Forgetting that snowflaked dimensions need joins. Now your dashboards have five-table joins where a star had three.
- Storing the same hierarchy both flat *and* snowflaked. Pick one source of truth.

## What's next

Two patterns that come up at intermediate-level warehouses: surrogate keys done right, and bridges for many-to-many.

→ [05-surrogate-keys-and-bridges.md](05-surrogate-keys-and-bridges.md)
