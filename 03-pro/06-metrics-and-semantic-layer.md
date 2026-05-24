# 6. Metrics layers and semantic models

## The one-sentence answer

A metrics layer is a thin definition layer that names business measures (revenue, active_users, churn_rate) once and binds them to the warehouse — so every dashboard, notebook, and BI tool computes them the same way.

## The problem it solves

You have a star schema. "Active users" is computed three different ways in three different dashboards:

- Dashboard A: `COUNT(DISTINCT user_id) WHERE login_count_30d >= 5`
- Dashboard B: `COUNT(DISTINCT user_id) WHERE last_login >= now() - 30 days`
- Dashboard C: `COUNT(DISTINCT user_id) WHERE has_session_in_period(30)`

Three definitions, three numbers, three angry meetings. The data model is fine — the definition layer above it is missing.

## The metric definition

A metric is named and described independently of where it's computed:

```yaml
# semantic/metrics.yml
metrics:
  - name: revenue
    description: "Sum of line_amount_usd for completed orders"
    type: sum
    sql: line_amount_usd
    model: fact_orders
    filters:
      - field: order_status
        operator: '='
        value: 'completed'
    dimensions:
      - date
      - customer
      - product
      - store

  - name: active_customers
    description: "Customers with a completed order in the last 30 days"
    type: count_distinct
    sql: customer_id
    model: fact_orders
    filters:
      - field: order_status
        operator: '='
        value: 'completed'
      - field: order_date
        operator: '>='
        value: 'now() - interval 30 day'
```

The semantic layer compiles each metric into SQL when a query is run, including the right joins to whichever dimensions the user asked for.

## What you get

1. **One source of truth per metric.** When finance changes "revenue" to exclude returns, you change one line.
2. **Cross-tool consistency.** A dashboard, a Slackbot, a Jupyter notebook, and a sales-ops spreadsheet all hit the same definition.
3. **Dimension-flexible aggregation.** `revenue by month`, `revenue by customer country`, `revenue by product category` all come from the same metric.
4. **Reduced model complexity.** You stop pre-computing every possible aggregate; the semantic layer does it on demand.

## Tools

- **dbt Semantic Layer (MetricFlow)** — yaml-based, compiles to SQL, integrates with BI tools.
- **Cube** — open source, GraphQL/REST API, popular outside the dbt ecosystem.
- **LookML** (Looker) — the original, tightly coupled to Looker.
- **Hand-rolled `int_metrics.sql`** — a single dbt intermediate model that hard-codes the metrics. Works for small teams.

The choice depends on your stack; the *concept* is the same regardless of tool.

## How metrics layers change modelling

Two notable shifts:

1. **Fewer derived columns on facts.** You used to add `is_repeat_customer`, `is_first_order`, `revenue_minus_returns` columns to your fact. With a metrics layer, these become metric definitions, not table columns. Facts stay narrower.
2. **Dimensions become more important.** The semantic layer joins the fact to dimensions on demand, so your dimensions need to be rich and conformed. Sloppy dimensions show up immediately as broken filters.

## A worked example

Without a metrics layer, "revenue per active customer in March 2024":

```sql
WITH active AS (
  SELECT DISTINCT customer_id FROM fact_orders
  WHERE order_status = 'completed'
    AND order_date >= '2024-03-01' AND order_date < '2024-04-01'
),
rev AS (
  SELECT SUM(line_amount_usd) AS revenue FROM fact_orders
  WHERE order_status = 'completed'
    AND order_date >= '2024-03-01' AND order_date < '2024-04-01'
)
SELECT rev.revenue * 1.0 / (SELECT COUNT(*) FROM active) AS revenue_per_active
FROM rev;
```

With a metrics layer:

```sql
SELECT METRIC('revenue') / METRIC('active_customers') AS revenue_per_active
FROM SEMANTIC_LAYER
WHERE order_date BETWEEN '2024-03-01' AND '2024-03-31';
```

(Exact syntax varies by tool.) Notice the analyst doesn't need to know `order_status = 'completed'` belongs in both. That filter lives in the metric definition.

## Common pitfalls

- Treating the semantic layer as a free pass to skip dimensional modelling. The semantic layer needs a star schema underneath; if your fact and dimensions are messy, the metrics are messy too.
- Defining metrics in BI tools instead of in the central layer. Now Looker has one definition and Cube has another. Same problem you started with.
- Over-parameterizing metrics ("revenue, but you can pass a status filter"). Metrics are supposed to be opinionated. If you need three versions of revenue, define three metrics, not one with knobs.
- Hand-coding metrics in dbt intermediate models then *also* defining them in MetricFlow. Pick one source of truth.

## What's next

Putting it all together: how to migrate between modelling styles when the warehouse outgrows its current shape.

→ [07-migration-patterns.md](07-migration-patterns.md)
