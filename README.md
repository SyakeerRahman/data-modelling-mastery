# Data Modelling Mastery

From zero to designing star schemas, snowflake schemas, SCD Type 2 dimensions, and Data Vault models that a real warehouse can live with.

This module is opinionated about Kimball. You learn dimensional modelling first because it is the most widely used pattern in production analytics, then you learn the snowflake variant, then you learn the alternatives (Data Vault, One Big Table) and when to pick each one.

## The three tiers

| Tier | Who it's for | Time |
|---|---|---|
| [01-beginner](01-beginner/README.md) | You know SQL `SELECT`/`JOIN` but have never designed a schema. | ~4 h |
| [02-amateur](02-amateur/README.md) | You can build a star schema but don't yet handle history, late-arriving data, or many-to-many. | ~6 h |
| [03-pro](03-pro/README.md) | You ship to a warehouse. You want Data Vault, OBT, dbt patterns, and migration playbooks. | ~8 h |

## Roadmap

```
                    +---------------------+
                    | 01-beginner          |
                    | OLTP -> OLAP shift   |
                    | star schema basics   |
                    +----------+-----------+
                               |
                               v
                    +---------------------+
                    | 02-amateur           |
                    | SCD, snowflake,      |
                    | bridge, conformed    |
                    +----------+-----------+
                               |
                               v
                    +---------------------+
                    | 03-pro               |
                    | Data Vault, OBT,     |
                    | dbt, metrics layer   |
                    +---------------------+
```

## Start here

→ [01-beginner/README.md](01-beginner/README.md)

## Companion files

- [cheatsheet.md](cheatsheet.md) — every modelling pattern grouped by intent.
- [glossary.md](glossary.md) — every term in plain English.
- [sample-project/](sample-project/) — a retail warehouse in DuckDB. Every lab runs against it.

## How to use this module

1. Read each lesson in order. They are short on purpose — no skipping.
2. Do every lab. Type the commands, don't just read them. Break things deliberately.
3. At the end of each tier, answer the checkpoint questions before moving up.

The labs assume Python 3.10+ and DuckDB. The [sample-project README](sample-project/README.md) has setup.
