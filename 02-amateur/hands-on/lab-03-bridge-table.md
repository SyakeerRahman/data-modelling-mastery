# Lab 3 — A bridge table for sale-to-salesperson attribution

**Goal:** Build a bridge table that splits revenue across multiple salespeople per order, with weighted allocation.

**Time:** ~35 min.

**You'll practice:** designing a group key, writing the bridge, querying with weighted allocation, recognizing over-counting.

**Prereq:** Beginner tier complete. `marts.fact_orders` exists.

---

## The setup

Pebble & Co has just hired in-store salespeople. Each completed order is credited to one or two of them, with a percentage split (the team lead gets credit for closing, the floor staff gets credit for assisting).

We don't have salespeople in the source yet — we'll create them.

## Step 1 — Build dim_salesperson

```sql
CREATE OR REPLACE TABLE marts.dim_salesperson AS
SELECT * FROM (VALUES
  (1, 'SP01', 'Mei',     'S01'),
  (2, 'SP02', 'Jordan',  'S01'),
  (3, 'SP03', 'Ravi',    'S01'),
  (4, 'SP04', 'Hana',    'S02'),
  (5, 'SP05', 'Theo',    'S02')
) AS t(salesperson_sk, salesperson_id, full_name, home_store_id);
```

Five salespeople; three at Brooklyn (S01), two at London (S02).

## Step 2 — Design the bridge

The relationship is fact-to-dimension, many-to-many: one order can have multiple salespeople, each weighted.

The pattern: introduce a `sale_group_sk` that names the *combination* of salespeople for a given sale. The fact references the group; the bridge maps the group to its members.

```sql
CREATE OR REPLACE TABLE marts.bridge_sale_salesperson AS
SELECT * FROM (VALUES
  (1, 1, 100.00),                          -- group 1: just Mei
  (2, 2, 100.00),                          -- group 2: just Jordan
  (3, 3, 100.00),                          -- group 3: just Ravi
  (4, 4, 100.00),                          -- group 4: just Hana
  (5, 5, 100.00),                          -- group 5: just Theo
  (6, 1, 60.00), (6, 2, 40.00),            -- group 6: Mei 60 / Jordan 40
  (7, 1, 70.00), (7, 3, 30.00),            -- group 7: Mei 70 / Ravi 30
  (8, 4, 50.00), (8, 5, 50.00)             -- group 8: Hana 50 / Theo 50
) AS t(sale_group_sk, salesperson_sk, allocation_pct);
```

Check: every group's allocations sum to 100.

```sql
SELECT sale_group_sk, SUM(allocation_pct) AS total
FROM marts.bridge_sale_salesperson
GROUP BY sale_group_sk
HAVING SUM(allocation_pct) <> 100;
```

Zero rows back = clean.

## Step 3 — Attach groups to orders

Real production: a load job assigns each order a group based on who was on shift. For the lab, we'll assign deterministically — orders in S01 cycle through groups 1, 2, 3, 6, 7; S02 cycles through 4, 5, 8.

```sql
CREATE OR REPLACE TABLE marts.fact_orders_attributed AS
WITH numbered AS (
  SELECT
    f.*,
    ROW_NUMBER() OVER (PARTITION BY ds.store_id ORDER BY f.order_line_sk) AS rn,
    ds.store_id
  FROM marts.fact_orders f
  JOIN marts.dim_store ds ON f.store_sk = ds.store_sk
)
SELECT
  n.* EXCLUDE (rn, store_id),
  CASE
    WHEN n.store_id = 'S01' THEN ((n.rn - 1) % 5) + 1     -- groups 1..5  (then 6,7 if mod 5 = 0,1)
    WHEN n.store_id = 'S02' THEN
      CASE ((n.rn - 1) % 3) WHEN 0 THEN 4 WHEN 1 THEN 5 ELSE 8 END
  END AS sale_group_sk
FROM numbered n;
```

Verify every fact row got a group:

```sql
SELECT COUNT(*) FROM marts.fact_orders_attributed WHERE sale_group_sk IS NULL;
```

Should be 0.

## Step 4 — Salesperson-attributed revenue (the right way)

```sql
SELECT
  s.full_name,
  SUM(f.line_amount_usd * b.allocation_pct / 100) AS attributed_revenue
FROM marts.fact_orders_attributed f
JOIN marts.bridge_sale_salesperson b ON f.sale_group_sk = b.sale_group_sk
JOIN marts.dim_salesperson         s ON b.salesperson_sk = s.salesperson_sk
WHERE f.order_status = 'completed'
GROUP BY s.full_name
ORDER BY attributed_revenue DESC;
```

The `* b.allocation_pct / 100` is the entire point. Without it the math is wrong; with it the math is right.

## Step 5 — Sanity check: attributed revenue should sum to total revenue

```sql
SELECT
  (SELECT SUM(line_amount_usd) FROM marts.fact_orders_attributed WHERE order_status = 'completed') AS total_revenue,
  (SELECT SUM(line_amount_usd * allocation_pct / 100)
   FROM marts.fact_orders_attributed f
   JOIN marts.bridge_sale_salesperson b ON f.sale_group_sk = b.sale_group_sk
   WHERE f.order_status = 'completed') AS attributed_revenue;
```

The two numbers must be equal (within rounding). If they aren't, your bridge is broken — either allocations don't sum to 100 per group, or some facts have no matching group.

## Break it on purpose

Drop the allocation multiplier:

```sql
SELECT
  s.full_name,
  SUM(f.line_amount_usd) AS not_really_revenue
FROM marts.fact_orders_attributed f
JOIN marts.bridge_sale_salesperson b ON f.sale_group_sk = b.sale_group_sk
JOIN marts.dim_salesperson         s ON b.salesperson_sk = s.salesperson_sk
WHERE f.order_status = 'completed'
GROUP BY s.full_name;
```

Sum these up. The total now exceeds the actual revenue, because shared-group orders are counted in full for each salesperson. **This is the most common bridge-table bug, and the one that's hardest to catch in code review because the SQL looks right.** Build the sanity check from Step 5 into your test suite.

Also try: make a group whose allocations don't sum to 100:

```sql
INSERT INTO marts.bridge_sale_salesperson VALUES (9, 1, 30.00), (9, 2, 30.00);
```

Re-run Step 5's sanity check. Use it on any new sale group.

Clean up: `DELETE FROM marts.bridge_sale_salesperson WHERE sale_group_sk = 9;`

## Checkpoint

1. Why does the bridge sit between a *group* and the dimension, rather than directly between fact and dimension?
2. What is the unit of `allocation_pct` — fraction (0.6), percentage (60), or basis points (6000)? What goes wrong if you mix conventions across two bridges?
3. Give one example outside sales attribution where you'd need a bridge table.
4. The sanity check in Step 5 caught a missing allocation multiplier. What other test would catch a group whose allocations didn't sum to 100?

→ Next tier: [../../03-pro/README.md](../../03-pro/README.md)
