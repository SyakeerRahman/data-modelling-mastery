# Tier 2 — Amateur

You will learn how dimensional modelling handles the things real warehouses face: change over time, many-to-many relationships, normalized hierarchies, and the internal classification of fact and dimension tables.

You will be able to: choose an SCD type per column with justification, build a Type 2 dimension with point-in-time joins, decide when to snowflake, and resolve a many-to-many relationship with a bridge table that doesn't over-count.

## Prerequisites

- Beginner tier complete and labs done.
- You can write a star-schema query that joins a fact to at least three dimensions.
- You know what surrogate keys are and why.

## Lessons

1. [Fact tables in depth](01-fact-tables-in-depth.md)
2. [Dimension tables in depth](02-dimensions-in-depth.md)
3. [Slowly Changing Dimensions (SCD)](03-slowly-changing-dimensions.md)
4. [Snowflake schema vs star](04-snowflake-vs-star.md)
5. [Surrogate keys and bridge tables](05-surrogate-keys-and-bridges.md)

## Labs

1. [SCD Type 2 by hand](hands-on/lab-01-scd2-by-hand.md)
2. [Star vs snowflake on the same data](hands-on/lab-02-star-vs-snowflake.md)
3. [A bridge table for sale-to-salesperson attribution](hands-on/lab-03-bridge-table.md)

## Checkpoint — you're ready for Tier 3 when you can…

- Classify a fact table as transactional, periodic snapshot, or accumulating snapshot, and justify the choice.
- Decide per-column whether to apply SCD Type 1, 2, 3, or 6 — and explain the reporting consequence.
- Write a point-in-time SCD Type 2 join and identify the two ways it can silently double-count.
- Build a bridge table with weighted allocation and write the sanity-check query that proves it adds up.
- Decide whether a dimension should snowflake based on hierarchy maintenance, storage, or sub-attribute reuse — not "it's more normalized."

→ Next: [03-pro/README.md](../03-pro/README.md)
