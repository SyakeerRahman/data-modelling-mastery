# 1. What data modelling actually is

## The one-sentence answer

Data modelling is deciding which tables exist, what each row in them means, and how they connect — *before* you write the SQL that depends on those decisions.

## The two worlds

Every database falls into one of two camps:

```
OLTP (transactional)              OLAP (analytical)
the app's database                the warehouse
-----------------------           --------------------
many small writes per second      few large reads per minute
"insert this order"               "sum sales by month"
normalized to avoid duplication   denormalized for query speed
the shape comes from forms        the shape comes from questions
```

Data modelling means something different in each world.

- In OLTP: **3NF normalization** — eliminate redundancy so updates stay consistent.
- In OLAP: **dimensional modelling** — duplicate freely so queries stay fast and readable.

This module is about the OLAP side. The first thing to internalize: you are not modelling the application, you are modelling the questions analysts will ask.

## Why this matters

You can write SQL on top of any schema. What changes with a good model:

- **Query speed**: a star schema with a date dimension lets the warehouse prune partitions. A pile of CTEs against raw tables can't.
- **Correctness**: declaring grain ("one row per order line") makes it obvious when a join double-counts.
- **Onboarding**: someone new can read `fact_orders` and `dim_customer` and guess what they hold. They cannot guess what `tbl_evt_log_v3_archived` holds.
- **Change**: when finance adds a new product hierarchy, you change one dimension. You do not refactor 40 dashboards.

## The smallest possible mental model

A warehouse table is either:

1. A **fact** — something that happened. `fact_orders`, `fact_logins`, `fact_page_views`.
2. A **dimension** — context describing the thing. `dim_customer`, `dim_product`, `dim_date`.

Facts have foreign keys to dimensions. That's it. Everything in the next 16 lessons builds on this.

## Common pitfalls

- Believing the app's database is "already modelled" and can be queried directly for analytics. It can, until it can't — usually around the time the second analyst joins.
- Skipping the model and going straight to "just one big query." Works for one report. Falls apart at five.
- Modelling the data you have instead of the questions you'll ask. Start with the questions.

## What's next

You'll learn the vocabulary modellers use: entities, attributes, relationships.

→ [02-entities-attributes-relationships.md](02-entities-attributes-relationships.md)
