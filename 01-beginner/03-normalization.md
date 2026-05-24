# 3. Normalization (briefly)

## The one-sentence answer

Normalization is the process of splitting a single wide table into smaller related tables so that each piece of information lives in exactly one place.

## Why "briefly"

Normalization is the right shape for OLTP databases. This is a dimensional modelling module — you will deliberately *denormalize* in the next lesson. But you have to understand what you're denormalizing away from, otherwise you'll do it wrong.

## The forms, fast

Take a single wide order table:

```
order_id | customer_id | customer_email   | customer_country | product_name | qty | price | order_ts
O5000    | C100        | ada@example.com  | UK               | Mug          | 2   | 12.50 | 2024-02-03
O5000    | C100        | ada@example.com  | UK               | Candle       | 1   | 22.00 | 2024-02-03
```

Two rows for one order. Customer info is duplicated.

**1NF** — Atomic values, no nested lists in a cell. (Already satisfied.)

**2NF** — Every non-key column depends on the whole primary key, not part of it. The primary key here is `(order_id, product_id)`. `customer_email` depends only on `order_id`, not on `product_id`. So it doesn't belong here. Split:

```
orders:        order_id, customer_id, order_ts
order_items:   order_id, product_id, qty, price
```

**3NF** — Every non-key column depends on the key, the whole key, and *nothing but the key*. `customer_email` and `customer_country` both depend on `customer_id`. So `customer_id` is a key for them — split again:

```
orders:        order_id, customer_id, order_ts
order_items:   order_id, product_id, qty, price
customers:    customer_id, email, country
products:      product_id, name
```

Now nothing is duplicated. If Ada updates her email, you change one row.

That's 3NF. Higher normal forms exist (BCNF, 4NF, 5NF, 6NF) but you will basically never need them. 3NF is the OLTP standard.

## Why this is bad for analytics

To answer "what was Ada's total spend in March?" you now join four tables. Multiply by 30 analysts asking 50 questions a day across 200 tables. Joining becomes the bottleneck — both for query speed and for the human writing the SQL.

The dimensional model solves this by deliberately re-introducing duplication, on purpose, in a controlled way. That's the next lesson.

## Common pitfalls

- Treating normalization as a moral virtue rather than a tradeoff. It is the right shape for one use case (transactional apps) and the wrong shape for another (analytics).
- Confusing "denormalized" with "messy." A denormalized table can be rigorously designed — it just has wider rows on purpose.
- Building an analytics warehouse in 3NF because "that's what the app uses." This is the most common mistake in this whole field.

## What's next

The mindset shift: stop modelling the data, start modelling the questions.

→ [04-the-dimensional-shift.md](04-the-dimensional-shift.md)
