# Lab 2 — Star vs snowflake on the same data

**Goal:** Build a snowflaked version of `dim_product` and compare query ergonomics, row counts, and storage against the flat star version.

**Time:** ~30 min.

**You'll practice:** snowflaking a hierarchy, writing the multi-table joins, knowing when each shape is the right call.

**Prereq:** Beginner tier complete. `marts.dim_product` and `marts.fact_orders` exist.

---

## Step 1 — Build the snowflake outriggers

The current `dim_product` is flat: `product_sk, sku, name, category, department, unit_price_usd`. The category and department repeat across many products.

Build `dim_department` first (top of the hierarchy):

```sql
CREATE OR REPLACE TABLE marts.dim_department AS
SELECT
  ROW_NUMBER() OVER (ORDER BY department) AS department_sk,
  department      AS department_name
FROM (SELECT DISTINCT department FROM marts.dim_product);
```

Then `dim_category` (mid-level, with FK to department):

```sql
CREATE OR REPLACE TABLE marts.dim_category AS
SELECT
  ROW_NUMBER() OVER (ORDER BY p.category)  AS category_sk,
  p.category                                AS category_name,
  d.department_sk
FROM (SELECT DISTINCT category, department FROM marts.dim_product) p
JOIN marts.dim_department d ON p.department = d.department_name;
```

Then the snowflaked product (no longer holds category/department strings, just an FK):

```sql
CREATE OR REPLACE TABLE marts.dim_product_snow AS
SELECT
  p.product_sk,
  p.product_id,
  p.sku,
  p.name,
  c.category_sk,
  p.unit_price_usd
FROM marts.dim_product p
JOIN marts.dim_category c ON p.category = c.category_name;
```

Verify row counts:

```sql
SELECT 'department' AS lvl, COUNT(*) FROM marts.dim_department
UNION ALL SELECT 'category', COUNT(*) FROM marts.dim_category
UNION ALL SELECT 'product',  COUNT(*) FROM marts.dim_product_snow;
```

Three departments, several categories, ten products.

## Step 2 — Same query, two shapes

**Star (the original):**

```sql
SELECT
  p.department,
  p.category,
  SUM(f.line_amount_usd) AS revenue
FROM marts.fact_orders f
JOIN marts.dim_product p ON f.product_sk = p.product_sk
WHERE f.order_status = 'completed'
GROUP BY 1, 2
ORDER BY revenue DESC;
```

**Snowflake (same answer, three joins):**

```sql
SELECT
  d.department_name,
  c.category_name,
  SUM(f.line_amount_usd) AS revenue
FROM marts.fact_orders f
JOIN marts.dim_product_snow p ON f.product_sk = p.product_sk
JOIN marts.dim_category     c ON p.category_sk = c.category_sk
JOIN marts.dim_department   d ON c.department_sk = d.department_sk
WHERE f.order_status = 'completed'
GROUP BY 1, 2
ORDER BY revenue DESC;
```

Same numbers. Twice the joins.

## Step 3 — When does the snowflake earn its keep?

Add an attribute that only exists at the *department* level — say, a department manager:

```sql
ALTER TABLE marts.dim_department ADD COLUMN manager_name VARCHAR;
UPDATE marts.dim_department SET manager_name = 'Lin'  WHERE department_name = 'Kitchen';
UPDATE marts.dim_department SET manager_name = 'Dev'  WHERE department_name = 'Home';
UPDATE marts.dim_department SET manager_name = 'Sam'  WHERE department_name = 'Office';
```

Now ask: "revenue by department manager":

```sql
SELECT d.manager_name, SUM(f.line_amount_usd) AS revenue
FROM marts.fact_orders f
JOIN marts.dim_product_snow p ON f.product_sk = p.product_sk
JOIN marts.dim_category     c ON p.category_sk = c.category_sk
JOIN marts.dim_department   d ON c.department_sk = d.department_sk
WHERE f.order_status = 'completed'
GROUP BY d.manager_name;
```

Could you have done this with the flat star? Yes — by repeating `manager_name` on every product row. But now every time a manager changes, you change every product row. The snowflake gives you a single update site.

## Step 4 — Reorganize the hierarchy

Simulate: "Stationery" moves from "Office" to "Home" (this is the kind of org change that happens twice a year in real businesses).

**On the snowflake:**

```sql
UPDATE marts.dim_category
SET department_sk = (SELECT department_sk FROM marts.dim_department WHERE department_name = 'Home')
WHERE category_name = 'Stationery';
```

One row updated.

**On the flat star:**

```sql
UPDATE marts.dim_product
SET department = 'Home'
WHERE category = 'Stationery';
```

Multiple rows (every Stationery product). For ten products it's nothing; for ten thousand it's a bigger update, more contention, more risk of partial failure.

Now reverse the snowflake change so labs continue clean:

```sql
UPDATE marts.dim_category
SET department_sk = (SELECT department_sk FROM marts.dim_department WHERE department_name = 'Office')
WHERE category_name = 'Stationery';
```

## Break it on purpose

Forget one join level in the snowflake query:

```sql
SELECT c.category_name, SUM(f.line_amount_usd)
FROM marts.fact_orders f
JOIN marts.dim_product_snow p ON f.product_sk = p.product_sk
-- forgot: JOIN marts.dim_category c ON p.category_sk = c.category_sk
GROUP BY c.category_name;
```

You'll get an error about `c.category_name` not being available. Snowflakes make missing joins loud, which is genuinely useful. But every snowflake query has more chances for the human writing it to get a join wrong.

## Checkpoint

1. Name the three legitimate reasons to snowflake from the previous lesson. Which one(s) applied in this lab?
2. The snowflake gave us a one-row update for a hierarchy change. What is the analogous benefit on the flat star, if any?
3. In a columnar warehouse where `category = 'Drinkware'` compresses heavily, does snowflaking still save storage? Why or why not?
4. For Pebble & Co's tiny size, is snowflaking justified? At what scale would your answer change?

→ Next: [lab-03-bridge-table.md](lab-03-bridge-table.md)
