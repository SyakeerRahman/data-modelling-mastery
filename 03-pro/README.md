# Tier 3 — Pro

You will learn the alternatives to Kimball (Data Vault, OBT), the modern tooling that shapes today's warehouses (dbt, metrics layers), the operational concerns (streaming + batch, aggregates), and the playbook for migrating between modelling styles without breaking what runs.

You will be able to: pick the right modelling style for a given context with reasoning, build a Data Vault skeleton with insert-only loading, collapse a star to OBT with reconciliation, and design a star → Vault or 3NF → star migration that won't break production dashboards.

## Prerequisites

- Amateur tier complete and labs done.
- You can build a star schema with SCD Type 2 and a bridge table.
- You've used dbt before, or you're willing to install it during Lab 1.

## Lessons

1. [Data Vault 2.0](01-data-vault-2.md)
2. [One Big Table (OBT)](02-one-big-table.md)
3. [Modelling for stream and batch](03-stream-and-batch.md)
4. [Modelling for the modern stack (dbt)](04-modelling-with-dbt.md)
5. [Aggregate tables and rollups](05-aggregates-and-rollups.md)
6. [Metrics layers and semantic models](06-metrics-and-semantic-layer.md)
7. [Migration patterns](07-migration-patterns.md)

## Labs

1. [Build the Pebble star as a dbt project](hands-on/lab-01-dbt-the-star.md)
2. [Build a Data Vault skeleton on the Pebble data](hands-on/lab-02-data-vault-skeleton.md)
3. [Collapse the star to OBT, with reconciliation](hands-on/lab-03-collapse-to-obt.md)

## Checkpoint — you're shipping a real warehouse when you can…

- Read a context (sources, team size, regulatory needs, query patterns) and recommend Kimball / Snowflake / OBT / Data Vault with concrete reasoning, not preference.
- Design a fact table to be idempotent under both batch and streaming loads, handling late-arriving facts and late-arriving dimensions.
- Lay out a dbt project (staging / intermediate / marts) with tests at every layer and snapshots replacing hand-rolled SCD Type 2.
- Decide when to pre-aggregate, knowing which measures are additive vs semi-additive vs non-additive — and never aggregate a non-additive measure by accident.
- Define metrics in a semantic layer once and trust they'll compute the same in dashboards, notebooks, and Slack.
- Plan a migration with dual-write, reconciliation tests, and one-dashboard-at-a-time cutover.

← Back to: [README.md](../README.md)
