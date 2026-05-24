# 1. Fact tables in depth

## The one-sentence answer

A fact table is defined by its grain, populated with measures and foreign keys, and classified by what kind of event it captures — transactional, periodic snapshot, or accumulating snapshot.

## Three kinds of fact tables

Every fact table is one of these three. Knowing which one you have changes everything about how you load and query it.

### Transactional fact

One row per event. The default.

```
fact_orders         one row per order line item
fact_page_views     one row per page view
fact_phone_calls    one row per call
```

Loaded by **insert-only**. You don't update yesterday's rows when today's data arrives. New event → new row.

### Periodic snapshot fact

One row per (subject, time period). Captures state, not events.

```
fact_account_balance_daily    one row per (account, day)
fact_inventory_weekly         one row per (store, product, week)
```

Loaded by **rebuild for the period**. Every Monday, you compute last week's snapshot. Old periods don't change.

Snapshot facts are **semi-additive** — you can sum across accounts on a given day, but you should not sum balances across days. You'd usually average instead.

### Accumulating snapshot fact

One row per process instance, updated as the process progresses.

```
fact_order_fulfillment    one row per order with columns:
                          order_placed_date_sk
                          payment_received_date_sk
                          picked_date_sk
                          shipped_date_sk
                          delivered_date_sk
```

Loaded by **update-in-place**. As the order moves through fulfillment, the same row gets new date-keys filled in. Ideal for measuring time-between-steps and bottleneck analysis.

## Measure types: additive, semi-additive, non-additive

Not every number on a fact is a measure. Of those that are, they fall into three buckets:

| Type | Can sum across | Example |
|---|---|---|
| Additive | All dimensions | Sales amount, units sold |
| Semi-additive | Some dimensions (not time) | Balance, inventory level |
| Non-additive | No dimensions (only averages) | Ratios, percentages, unit price |

Store the *components* of non-additive measures, not the result. Store `quantity` and `amount`, derive `unit_price` at query time. Otherwise SUM lies to you.

## Factless facts

Sometimes the event itself is the measure. There are no numbers.

```sql
CREATE TABLE fact_class_attendance (
  date_sk    INTEGER,
  student_sk BIGINT,
  class_sk   BIGINT
  -- no measure columns at all
);
```

Count rows to answer questions: "how many classes did each student attend?" `COUNT(*)`.

A second use: tracking things that *didn't* happen. Outer-join a factless attendance table against the cross-product of (date, student, class) to find absences.

## Degenerate dimensions

The fact has identifiers (`order_id`, `invoice_number`) that don't have any other attributes. You don't create `dim_order` just to hold the ID. Keep it on the fact:

```sql
fact_orders.order_id          -- degenerate dimension
fact_orders.order_item_id     -- degenerate dimension
```

Useful for: drilling back to the source system, grouping line items by order, dedup.

## Common pitfalls

- Storing pre-aggregated measures next to per-row measures on the same fact. Mixing grains in one row is always a bug. Build a separate aggregate fact if you need it.
- Computing unit_price and storing it on the fact. Now SUM(unit_price) makes no sense. Store the components.
- Mistaking a snapshot fact for transactional and trying to sum balances across days.
- Letting accumulating snapshots grow update-in-place forever without partitioning. They get expensive fast.

## What's next

The other half of the schema: how dimensions get more sophisticated than "a wide table of attributes."

→ [02-dimensions-in-depth.md](02-dimensions-in-depth.md)
