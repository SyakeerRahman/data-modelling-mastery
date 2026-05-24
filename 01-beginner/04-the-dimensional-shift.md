# 4. The dimensional shift

## The one-sentence answer

Stop modelling tables that mirror your application's screens, and start modelling tables that answer questions your business actually asks.

## The Kimball move

Ralph Kimball's contribution was reframing the problem. He said: every business runs on **processes** (placing an order, shipping a package, logging in). Each process produces **events**. Around each event, there is **context** (who, what, where, when).

```
        WHEN                  WHO
        dim_date  ───►  fact  ◄───  dim_customer
                       (event)
        dim_store ───►        ◄───  dim_product
        WHERE                   WHAT
```

The event is a `fact`. The context is `dimensions`. The shape is called a **star** because of how it looks when drawn — fact in the middle, dimensions radiating out.

## Why this works

Three reasons:

1. **Predictable joins.** Every analytical query has the same shape: `fact JOIN dim ON fact.dim_sk = dim.dim_sk`. Once you know one star, you know them all.
2. **Wide dimensions, narrow facts.** Dimensions are short (thousands to millions of rows) and wide (many descriptive columns). Facts are long (billions of rows) and narrow (FKs + measures). Columnar warehouses love this shape.
3. **Aligned with how people think.** "Sales by store, by month, by category." That sentence translates directly into a star query: filter and group by dimension attributes, aggregate fact measures.

## The contrast

Look at the same retail company in two shapes:

**3NF (OLTP-style):**

```
customers → orders → order_items → products
                          ↓
                       stores
```

A monthly sales report joins five tables, two of them just to get the country and category strings.

**Star schema:**

```
fact_orders (one row per order line)
  ├── dim_date     (one row per day, with month/quarter/year already computed)
  ├── dim_customer (one row per customer, with country/segment/etc.)
  ├── dim_product  (one row per product, with category/department flat)
  └── dim_store    (one row per store, with city/country flat)
```

The same monthly sales report joins one fact to four dimensions, all on simple integer surrogate keys. The query reads top-to-bottom in the order a human would explain it.

## "But isn't this duplicating data?"

Yes. On purpose. In a warehouse:

- Storage is cheap.
- Updates are rare (we rebuild dimensions, we don't update individual customer rows).
- Reads are everything.

So we pay for read speed with storage. That's the trade. The rest of this module is about how to make that trade well.

## Common pitfalls

- Reading the Kimball book once and concluding "stars everywhere, always." Star schemas are a default, not a religion. Pro-tier covers when to break the pattern.
- Building stars on top of un-cleaned source data. Always have a staging layer between raw and star (you'll see this in the sample-project).
- Letting dimensions get out of sync between fact tables. The fix is "conformed dimensions" — same `dim_customer` used by every fact that needs a customer.

## What's next

The mechanics of building a star schema: fact tables, dimension tables, surrogate keys.

→ [05-star-schema-basics.md](05-star-schema-basics.md)
