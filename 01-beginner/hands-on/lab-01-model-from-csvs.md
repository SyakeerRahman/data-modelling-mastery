# Lab 1 — Model the Pebble & Co retail business from raw CSVs

**Goal:** Look at five raw CSVs, draw an ER diagram on paper, then verify it by querying the loaded tables.

**Time:** ~30 min.

**You'll practice:** reading source data, identifying entities and relationships, declaring grain.

**Prereq:** sample-project loaded — `python run.py --layer raw` has been run.

---

## Step 1 — Inspect the raw files

```powershell
cd sample-project
python run.py --layer raw
```

Then list the loaded tables:

```bash
duckdb warehouse.duckdb -c "DESCRIBE raw.customers"
duckdb warehouse.duckdb -c "DESCRIBE raw.products"
duckdb warehouse.duckdb -c "DESCRIBE raw.stores"
duckdb warehouse.duckdb -c "DESCRIBE raw.orders"
duckdb warehouse.duckdb -c "DESCRIBE raw.order_items"
```

For each table, look at the first few rows:

```bash
duckdb warehouse.duckdb -c "SELECT * FROM raw.orders LIMIT 5"
```

## Step 2 — Draw the ER diagram

On paper or in a text file, draw the five entities and the relationships between them. Aim for something like:

```
customers ──< orders >── stores
                ↓
            order_items ──> products
```

Mark each relationship with its cardinality (one-to-many, many-to-many).

Questions to settle while drawing:
- What is the natural key of each entity?
- Is the relationship between `orders` and `products` direct or through a bridge?
- Where does `quantity` live — `orders` or `order_items`?

## Step 3 — Declare the grain of each table

Write down, in one sentence each:

- The grain of `raw.customers` is...
- The grain of `raw.orders` is...
- The grain of `raw.order_items` is...

Then verify with SQL — count distinct vs total:

```sql
SELECT COUNT(*) AS rows, COUNT(DISTINCT order_id) AS distinct_orders
FROM raw.orders;

SELECT COUNT(*) AS rows,
       COUNT(DISTINCT (order_id, product_id)) AS distinct_pairs
FROM raw.order_items;
```

If `rows = distinct_orders`, the grain of `orders` is "one row per order." If not, the grain is something else and you need to find what.

## Step 4 — Check the foreign keys actually line up

Every `order.customer_id` should exist in `customers.customer_id`:

```sql
SELECT o.customer_id
FROM raw.orders o
LEFT JOIN raw.customers c ON o.customer_id = c.customer_id
WHERE c.customer_id IS NULL;
```

Zero rows = clean. Any rows back = orphan references (this is real data after all — except for now it isn't, the sample is clean).

Repeat for `order_items.order_id → orders.order_id` and `order_items.product_id → products.product_id`.

## Break it on purpose

Break referential integrity yourself and see what queries do:

```sql
INSERT INTO raw.order_items VALUES
  ('OI9999', 'O9999', 'P200', 1, 12.50);
```

Now re-run the orphan check from Step 4 on `order_items`. You should see one row back: `O9999`.

Run a sum that joins orders and order_items:

```sql
SELECT SUM(oi.quantity * oi.unit_price_usd) AS revenue
FROM raw.orders o
JOIN raw.order_items oi ON o.order_id = oi.order_id;
```

Then change `JOIN` to `LEFT JOIN`. Compare. The inner join silently drops your orphan. The left join keeps it but produces `NULL`s. **Choose your join based on whether silent drops are okay.** Almost always: they aren't.

Clean up:

```sql
DELETE FROM raw.order_items WHERE order_item_id = 'OI9999';
```

## Checkpoint

1. What is the grain of `raw.order_items`?
2. Which entity is the bridge between orders and products, and why is it necessary?
3. If a customer changes their email, how many rows change in this raw model? How is that different from a star schema?
4. You see `SELECT COUNT(*) FROM raw.orders` returns 20 but `SELECT COUNT(DISTINCT order_id)` returns 18. What does that mean about the model, and what would you do next?

→ Next: [lab-02-build-the-star.md](lab-02-build-the-star.md)
