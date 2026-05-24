# 3. Modelling for stream and batch

## The one-sentence answer

When events arrive both as continuous streams and as periodic batch loads, your model has to be deterministic regardless of which path delivered a given record — which means thinking about idempotency, late-arriving data, and event time vs processing time before the modelling, not after.

## Two clocks

Every event has two timestamps:

- **Event time** — when the thing actually happened (`order_ts = 2024-03-01 10:00`).
- **Processing time** — when the warehouse saw it (`load_ts = 2024-03-02 02:14`).

In a pure batch world, you can often pretend these are the same. In a streaming or hybrid world, you can't. A row that arrives Tuesday for Monday's data is **late-arriving** — and your model has to handle it correctly.

The rule: **partition and group by event time, not processing time, in any user-facing report.** Use processing time only for operational dashboards ("what did the loader do today").

## Idempotency

A load is idempotent when re-running it produces the same result. This is non-negotiable for streaming pipelines where retries are normal.

The model decisions that make a fact table idempotent:

1. **Every fact row has a deterministic primary key.** Usually a hash of (source_id, event_ts) or just the source's row ID. If the same event arrives twice, it overwrites itself instead of duplicating.
2. **Loads MERGE, they don't INSERT.** Streaming pipelines should `MERGE INTO fact ... ON match-key WHEN MATCHED UPDATE WHEN NOT MATCHED INSERT`.
3. **Dimensions resolve at load time using natural key + event time.** If the fact arrives late, look up the dimension version that was valid at the event's moment, not "now."

## Late-arriving fact, on-time dimension

The fact arrives late; the dimension already moved on.

Example: an order placed on 2024-03-01 lands in the warehouse on 2024-04-15. By then, the customer has changed countries (SCD Type 2 captured the change on 2024-04-01).

The fact must point at the **historical** dimension version (UK), not the current one (US). This is exactly what SCD Type 2 was built for. The loader does:

```sql
-- At fact-load time, look up the dim version valid at event_ts
SELECT customer_sk
FROM dim_customer_scd2
WHERE customer_id = 'C100'
  AND '2024-03-01' BETWEEN valid_from AND valid_to;
```

If your loader uses `WHERE is_current` instead, late-arriving facts attribute to the wrong dim version. Subtle, catastrophic.

## Late-arriving dimension

The dimension arrives late; facts referencing it are already in the warehouse with a placeholder.

Pattern: store the natural key on the fact (always) and resolve to surrogate key at query time, *not* at load time. When the dimension catches up, queries automatically see the right answer.

Cost: every query is now a natural-key join, which is slower than a pre-resolved surrogate-key join. Trade-off.

The alternative: load the fact with a sentinel `customer_sk = -1` ("unknown customer"), and reprocess the fact once the dimension lands. More complex but more performant at query time.

## Lambda and Kappa architectures

Two patterns for handling stream + batch:

**Lambda** — separate pipelines for streaming (fast, approximate) and batch (slow, exact). Reports overlay them. Hard to maintain (two codebases, two models).

**Kappa** — single streaming pipeline; batch is just a replay of the stream. Simpler conceptually, harder to implement (stream processors need to be deterministic).

From a modelling standpoint, both push you toward the same constraints: deterministic keys, MERGE-based loads, event-time partitioning.

## Modelling for replay

If you can replay the stream from any point, you can rebuild the warehouse from scratch. This is the holy grail and worth designing for:

- **Keep all source events** (raw layer is immutable and dated).
- **Make every transformation deterministic** (no `now()`, no random samples).
- **Version your transformation code.** A replay needs both the data and the SQL that produced it.

This is why Data Vault (insert-only) and modern dbt (versioned SQL) align so well with streaming — both make replay tractable.

## Common pitfalls

- Using `now()` or `current_date` in transformations. Replay produces different results. Use a passed-in `as_of_ts` parameter instead.
- Partitioning fact tables by load date instead of event date. "Sales for March" pulls February rows that loaded on March 1, missing March rows that loaded on April 1. Always partition by event date.
- Streaming pipeline INSERTing without a primary key constraint. One retry duplicates a million rows.
- SCD Type 2 dimension joined with `is_current` from a late-arriving fact loader. The fact attributes to the wrong dim version, silently.

## What's next

How modern transformation tools (dbt being the dominant one) shape what's idiomatic in dimensional modelling today.

→ [04-modelling-with-dbt.md](04-modelling-with-dbt.md)
