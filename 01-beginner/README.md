# Tier 1 — Beginner

You will learn what a data model is, why analytics warehouses look nothing like application databases, and how to build a working star schema from raw CSVs.

You will be able to: read an ER diagram, declare grain before writing SQL, build a fact table joined to dimensions with surrogate keys, and write analytical queries that read like English.

## Prerequisites

- You can read and write basic SQL (`SELECT`, `WHERE`, `GROUP BY`, `JOIN`).
- You have Python 3.10+ installed.
- You've cloned this repo and can `cd` into it.

You do **not** need any prior experience with warehouses, Kimball, or dbt.

## Lessons

1. [What data modelling actually is](01-what-is-data-modelling.md)
2. [Entities, attributes, relationships](02-entities-attributes-relationships.md)
3. [Normalization (briefly)](03-normalization.md)
4. [The dimensional shift](04-the-dimensional-shift.md)
5. [Star schema basics](05-star-schema-basics.md)

## Labs

1. [Model the Pebble & Co retail business from raw CSVs](hands-on/lab-01-model-from-csvs.md)
2. [Build the Pebble star schema, by hand](hands-on/lab-02-build-the-star.md)
3. [Same question, two models](hands-on/lab-03-query-and-compare.md)

## Checkpoint — you're ready for Tier 2 when you can…

- Look at a set of raw tables and sketch an ER diagram with cardinalities.
- State the grain of a fact table in one sentence, before writing SQL.
- Explain to a colleague why warehouses use surrogate keys and not natural keys.
- Write a star-schema query that filters and groups by attributes from at least two dimensions.
- Identify when a join inflated row counts (the grain broke) and what to do about it.

→ Next: [02-amateur/README.md](../02-amateur/README.md)
