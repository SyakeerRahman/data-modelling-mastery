# 1. Data Vault 2.0

## The one-sentence answer

Data Vault splits the warehouse into hubs (business keys), links (relationships), and satellites (descriptive history) — insert-only, audit-friendly, ugly to query directly, and the right call when you have many source systems and need to keep every version of everything.

## When you'd reach for it

Three signals together justify Data Vault:

1. **Many source systems**, each with their own version of "customer."
2. **Regulatory requirement to never lose a value** (banking, insurance, healthcare).
3. **A team that will build a *separate* presentation layer on top** — usually star schemas — because Vault is not for direct querying.

If you don't have all three, Kimball is almost certainly the right call.

## The three structures

### Hubs — unique business keys

One row per business key, ever.

```sql
CREATE TABLE hub_customer (
  customer_hk     VARCHAR(64) PRIMARY KEY,    -- hash of business key
  customer_bk     VARCHAR,                     -- the business key itself
  load_ts         TIMESTAMP,
  record_source   VARCHAR                      -- which source system
);
```

If three source systems all reference `customer_id = 'C100'`, the hub has one row. The `_hk` (hash key) is a hash of the business key — surrogate-key-like but parallelizable across loaders.

### Links — relationships between hubs

One row per unique combination of hub keys.

```sql
CREATE TABLE link_order_customer (
  link_hk       VARCHAR(64) PRIMARY KEY,  -- hash of (order_hk, customer_hk)
  order_hk      VARCHAR(64),
  customer_hk   VARCHAR(64),
  load_ts       TIMESTAMP,
  record_source VARCHAR
);
```

If the same order-customer pair is re-asserted from a different source, no new row. Links are insert-once.

### Satellites — descriptive history

One row per (hub or link key, change moment). This is where SCD-Type-2-style history lives.

```sql
CREATE TABLE sat_customer (
  customer_hk    VARCHAR(64),
  load_ts        TIMESTAMP,
  hash_diff      VARCHAR(64),     -- hash of all descriptive columns
  email          VARCHAR,
  full_name      VARCHAR,
  country        VARCHAR,
  record_source  VARCHAR,
  PRIMARY KEY (customer_hk, load_ts)
);
```

On each load: compute `hash_diff` for the incoming row; if it differs from the latest satellite row for that customer, insert a new satellite row. If it matches, do nothing.

Result: every change to any descriptive attribute is captured with a timestamp. You can reconstruct "what did this customer look like on 2024-03-15" by joining `customer_hk` to the satellite row whose `load_ts` is the largest ≤ 2024-03-15.

## Why insert-only matters

No updates, ever. No deletes, ever. Three consequences:

1. **Audit by default.** Every value the warehouse ever knew is still there.
2. **Parallel loading.** Multiple loaders can write hubs and satellites concurrently with no coordination, because every insert is independent.
3. **Reproducibility.** Re-running yesterday's load produces the same result. You can replay history.

The cost: querying Vault directly is painful (5+ table joins for a "current customer email" query). You build a **presentation layer** of star schemas on top, and analysts query that.

## The architecture

```
sources  ──►  Raw Vault  ──►  Business Vault  ──►  Information Marts (stars)
              (hubs/links/sats)  (computed sats,    (Kimball stars over Vault)
                                  business rules)
```

- **Raw Vault** mirrors the source faithfully (no transformations, no business logic).
- **Business Vault** adds computed satellites with business rules baked in.
- **Information Marts** are star schemas built on top — what analysts actually query.

## Comparison with Kimball

| | Kimball | Data Vault |
|---|---|---|
| Loading | UPDATE on SCD2 | INSERT only |
| Query | Direct against marts | Through a built mart layer |
| History | Per-column (SCD type choice) | Full, automatic |
| Setup cost | Medium | High |
| Querying cost | Low | High (or low if you mart on top) |
| Right when | Single source, focused analytics | Many sources, audit, replayability |

## Common pitfalls

- Building a Data Vault for a single-source warehouse "because it's modern." You added complexity without any of the benefits.
- Querying the Vault directly from BI tools. The complaint will be "this warehouse is unusable." Build the mart layer.
- Skipping `hash_diff` and re-inserting satellite rows even when nothing changed. The satellite explodes.
- Vault without a presentation layer is incomplete. It is *intermediate* — never the final shape analysts see.

## What's next

The pendulum swing away from heavy modelling: One Big Table, and when collapsing your star into a single wide table is the right call.

→ [02-one-big-table.md](02-one-big-table.md)
