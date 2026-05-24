# Glossary

One definition per term. Plain English.

**Additive fact** — A numeric measure you can sum across every dimension. Sales amount is additive. A bank balance is not (you can sum balances by account but not across time).

**Aggregate table** — A pre-summarized fact table at a coarser grain (e.g. daily sales by store, derived from per-order facts). Trades storage for query speed.

**Attribute** — A descriptive column on a dimension. `customer.country` is an attribute.

**Bridge table** — A table that resolves a many-to-many relationship between a fact and a dimension, or between two dimensions. Used for things like "one sale assigned to multiple salespeople."

**Bus matrix** — Kimball's grid of business processes (rows) × shared conformed dimensions (columns). Your warehouse plan on one page.

**Conformed dimension** — A dimension used identically across multiple fact tables. `dim_date` and `dim_customer` are almost always conformed.

**Data Vault 2.0** — A modelling style of hubs (business keys), links (relationships), and satellites (descriptive attributes). Insert-only, audit-friendly, ugly to query directly.

**Degenerate dimension** — A dimension attribute that lives on the fact table because it has no other attributes worth a separate table (e.g. order number).

**Denormalization** — Combining attributes from multiple normalized tables into one wider table. The defining move of dimensional modelling.

**Dimension** — A table of descriptive context: who, what, where, when, how. Almost always wider and shorter than the fact table.

**Dimensional modelling** — The Kimball approach: model the business as facts (events) surrounded by dimensions (context).

**Fact** — A row representing a business event. The grain is what one row means.

**Factless fact** — A fact table with no measures, just foreign keys. Used to record events like "student attended class on date X."

**Foreign key** — A column in one table that references the primary key of another.

**Grain** — The level of detail one fact row represents. "One row per order line item." Declare it first; the rest follows.

**Hub (Data Vault)** — A table of unique business keys (e.g. all customer IDs ever seen, deduplicated).

**Junk dimension** — A dimension that groups several low-cardinality flags into one table to avoid polluting the fact with raw flags.

**Kimball** — Ralph Kimball; the methodology of dimensional modelling. Star schemas, conformed dimensions, bus matrix.

**Late-arriving fact** — A fact event that lands in the warehouse after the dimensions for it have moved on (e.g. a backdated order). Forces a point-in-time lookup, not a "current" lookup.

**Link (Data Vault)** — A table representing a relationship between two or more hubs (e.g. order ↔ customer).

**Natural key** — The key that identifies a row in the source system (e.g. `customer_id = "C100"`).

**Normalization** — Splitting tables to eliminate redundancy. 1NF, 2NF, 3NF, BCNF — most apps stop at 3NF.

**OBT (One Big Table)** — A single wide denormalized table containing facts and all dimension attributes. Common in modern columnar warehouses.

**OLAP** — Online Analytical Processing. Queries that scan large ranges, aggregate, group by. The job of a warehouse.

**OLTP** — Online Transaction Processing. Queries that read and write a few rows fast. The job of an app database.

**Outrigger** — A second-level dimension table that hangs off another dimension. The defining feature of a snowflake.

**Point-in-time query** — A query that asks "what did this look like as of date X?" Requires Type 2 history.

**Primary key** — The column(s) that uniquely identify a row.

**Role-playing dimension** — One physical dimension used in multiple roles (e.g. `dim_date` aliased as `order_date`, `ship_date`, `return_date`).

**Satellite (Data Vault)** — A table holding descriptive attributes for a hub or link, with full history (insert-only).

**SCD (Slowly Changing Dimension)** — How a dimension handles updates to its attributes over time. Types 0/1/2/3/6.

**Semi-additive fact** — A measure you can sum across some dimensions but not others. Bank balance is semi-additive: sum across accounts, average across days.

**Snowflake schema** — A star schema where some dimensions are normalized into multiple tables (e.g. `dim_product` → `dim_category` → `dim_department`).

**Star schema** — A fact table in the middle, dimension tables around it. The default analytics shape.

**Surrogate key** — A meaningless integer assigned by the warehouse to uniquely identify a dimension row. Decouples the warehouse from source-system keys.

**3NF (Third Normal Form)** — A normalization level: every non-key column depends on the key, the whole key, and nothing but the key. The shape of most OLTP databases.
