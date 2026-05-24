# 7. Migration patterns

## The one-sentence answer

Warehouses don't stay in one shape — they migrate from 3NF to star, star to OBT, star to Data Vault, or some combination, and doing it without breaking the dashboards in flight is its own craft.

## The four common moves

1. **3NF → star** (the most common starter migration).
2. **Star → snowflake** on one dimension (rarely a wholesale change).
3. **Star → OBT** for a specific use case.
4. **Star or 3NF → Data Vault** (the heaviest migration).

There is also **OBT → star** (you went too flat and need conformed dimensions back), but that's usually a partial rewrite, not a "migration."

## The dual-write pattern

The single most important migration tool. The shape:

```
sources ──► old model ──► old dashboards
       └──► new model ──► (initially: nothing)
```

Both models build in parallel from the same sources. The old dashboards keep working. You add tests that verify the new model's numbers match the old model's numbers for the same questions. When they match for a sustained period (weeks), you cut dashboards over one at a time.

**Never cut over all at once.** Cut over the highest-traffic dashboard first; let it run alongside the old one for a sprint; check for complaints; repeat.

## 3NF → star migration

The typical first migration. You inherited a warehouse that's basically a copy of the OLTP, and analysts are writing 200-line CTEs to answer simple questions.

The sequence:

1. **Pick one business process.** Don't migrate everything. Pick the one analysts complain about most.
2. **Sketch the bus matrix** for that process. Dimensions × facts. (Even though you only have one fact today.)
3. **Build the star next to the 3NF**, not replacing it. New schema (`marts.fact_*`, `marts.dim_*`).
4. **Backfill from source history**, not from the 3NF warehouse. The 3NF warehouse may have its own deduplication or filtering you don't want to inherit.
5. **Reconcile**: pick five questions analysts already answer; run them against both models; numbers must match.
6. **Migrate the noisiest dashboard first.** It's the one with the most testers.
7. **Decommission the 3NF tables** only when nothing references them. Then wait two more weeks before deleting (always).

## Star → OBT migration

Usually scoped: "this team's dashboards are slow; let's give them an OBT for their fact."

1. The OBT lives **downstream** of the star (in a separate schema or dataset).
2. The OBT's grain inherits the fact's grain. No widening it. If you need a different grain, build a different OBT.
3. The OBT must rebuild when the star rebuilds. Tie them in the dependency graph.
4. Test that aggregate measures on the OBT match the same aggregates on the star. Discrepancies usually point to a missing dimension version (SCD Type 2 frozen at different times).

## Star → Data Vault migration

The heaviest move. Usually triggered by: new source systems joining, a regulatory requirement landing, or a merger.

Three layers grow simultaneously:

1. **Raw Vault** loads from sources. Stars keep loading from sources for now.
2. **Information Marts** start as identical replacements for the existing stars, built off the Vault.
3. **Cutover dashboards one at a time** from old stars to information marts.

The transitional period (where Raw Vault, old stars, and information marts all exist) can last six months. Plan for it; don't pretend you'll be fast.

## Migration tests that catch problems

Three types of tests beyond the usual unit-level data tests:

**Reconciliation tests**: same business question, two models, numbers compared.

```sql
SELECT
  (SELECT SUM(line_amount_usd) FROM old_warehouse.sales WHERE date = ...) AS old_revenue,
  (SELECT SUM(revenue)         FROM marts.fact_orders   WHERE date = ...) AS new_revenue;
```

Compare daily. Tolerance: 0% for a healthy migration.

**Dimensional consistency tests**: every dimension key on the new fact must exist in the new dimension. No orphans.

**Time-travel tests** (if applicable): for any pick of `as_of_date`, the historical answer must match a snapshot of the old system from that date.

## What never works

- **Big-bang cutover.** Even when you're sure. Even on weekends. Even with three war rooms. Something will break that you didn't think to check, and rollback at 3am is not where you want to be.
- **Skipping reconciliation because "the new model is obviously better."** The numbers diverge for reasons you cannot anticipate, and a stakeholder finds out by getting the wrong number in a board meeting.
- **Renaming columns during the migration.** Migration is hard enough; rename is a separate, later, deliberate operation.
- **Building the new model in isolation for six months and then revealing it.** No feedback, no early dashboard validation, no buy-in. Migrate visibly.

## A migration playbook

For any migration, write down before you start:

1. Why are we doing this? (One paragraph. If you can't, don't.)
2. What is the smallest unit we'll migrate first?
3. How long will the dual-write period last?
4. What are the reconciliation queries?
5. Who is the single accountable owner?
6. What's the rollback plan?

If any of those answers is "we'll figure it out," go back to step 1.

## Common pitfalls

- Treating migration as a code change instead of a stakeholder coordination problem. The hard part is rarely the SQL.
- Migrating definitions during a structural migration. Move the model first; redefine metrics in a separate sprint.
- Underestimating the time the old model stays alive. Plan for it; budget the cost.
- Cutting over a dashboard without notifying the owner, then "discovering" the migration in their slack rant.

## What's next

The labs. You'll build a dbt project producing the Pebble star, then build a Vault skeleton, then collapse a star to OBT — using the migration pattern.

→ [hands-on/lab-01-dbt-the-star.md](hands-on/lab-01-dbt-the-star.md)
