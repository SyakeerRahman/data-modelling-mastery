# 2. Dimension tables in depth

## The one-sentence answer

Most dimensions are wide, flat, and full of strings — but the ones worth naming are: conformed, role-playing, degenerate, junk, mini, and bridge.

## Conformed dimensions

A dimension used identically across multiple fact tables.

```
fact_orders     ──► dim_customer
fact_logins     ──► dim_customer    (same dim_customer)
fact_returns    ──► dim_customer
```

The win: you can join across stars on the conformed dimension. "Show me customers who logged in but never ordered." That cross-process question is only possible because the same `customer_sk` means the same customer in every fact.

**The bus matrix** is Kimball's tool for tracking this. A grid: rows are business processes (fact tables), columns are dimensions. A checkmark in the cell means "this fact uses this dimension." Done well, the matrix is your warehouse roadmap on one page.

## Role-playing dimensions

One physical dimension joined into a fact in multiple roles.

```sql
-- fact_orders has THREE date columns:
order_date_sk   INTEGER  -- when ordered
ship_date_sk    INTEGER  -- when shipped
return_date_sk  INTEGER  -- when returned (nullable)

-- All three point to the same dim_date.
-- At query time, alias:
SELECT ...
FROM fact_orders f
JOIN dim_date od ON f.order_date_sk  = od.date_sk
JOIN dim_date sd ON f.ship_date_sk   = sd.date_sk
JOIN dim_date rd ON f.return_date_sk = rd.date_sk;
```

Don't duplicate the date table. Just alias it.

## Degenerate dimensions

Identifiers on the fact with no separate table (covered in the previous lesson — `order_id` on `fact_orders`).

## Junk dimensions

Several low-cardinality flags that don't fit anywhere else. Putting them all on the fact pollutes it; making one dim per flag is overkill. Combine into a junk dimension:

```sql
CREATE TABLE dim_order_flags (
  order_flags_sk  INTEGER PRIMARY KEY,
  is_gift         BOOLEAN,
  is_first_order  BOOLEAN,
  channel         VARCHAR,   -- 'web', 'phone', 'in_store'
  payment_method  VARCHAR    -- 'card', 'cash', 'bank_transfer'
);
```

Pre-populate with the cross-product of all combinations (here: 2 × 2 × 3 × 3 = 36 rows). The fact stores `order_flags_sk` instead of four columns.

The rule: combine flags into a junk dim when (a) each has few values and (b) combinations are bounded.

## Mini dimensions

Some attributes on a dimension change *much* more often than the others. If you Type 2 the whole dimension, the row count explodes.

Example: `dim_customer` has stable info (name, signup date) and volatile info (lifetime_spend_bucket, lifetime_orders_bucket). Split:

```
dim_customer:        stable attributes only, slow-changing
dim_customer_state:  volatile attributes, changes daily/weekly
```

Both have surrogate keys. The fact references *both*.

## Bridge tables

For many-to-many relationships between a fact and a dimension, or between two dimensions.

Example: a sale credited to multiple salespeople.

```
fact_sales       (sale_sk, ... , sale_group_sk)
bridge_sale_salesperson  (sale_group_sk, salesperson_sk, allocation_pct)
dim_salesperson  (salesperson_sk, ...)
```

`sale_group_sk` represents a *group* of salespeople. Each row in the bridge weights the salesperson's share. To get "revenue per salesperson," fact ⨯ bridge then multiply `amount * allocation_pct`.

Bridges are the most error-prone construct in dimensional modelling. They almost always need an allocation rule (equal split? percentage? primary owner?) — and the rule has to be a property of the bridge row, not implicit in the query.

## Common pitfalls

- Building a separate `dim_customer` per fact table because each team owns their fact. You lose conformed dimensions and cross-process analysis. Fix: shared dim layer, owned by the warehouse team, not the report team.
- Junk dim with combinations that explode (don't combine 10 flags with 100 values each into one table — at some point a separate dim is better).
- Bridge tables without an allocation column. The aggregation will be wrong and nobody will notice until a quarter-end recon fails.
- Date dimension built once for one year and not refreshed. New year arrives, queries return NULLs.

## What's next

The single most important pattern in dimensional modelling for handling change over time: SCD Type 2.

→ [03-slowly-changing-dimensions.md](03-slowly-changing-dimensions.md)
