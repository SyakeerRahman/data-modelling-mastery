# 2. Entities, attributes, relationships

## The one-sentence answer

An entity is a noun your business cares about, an attribute is something you know about it, and a relationship is how two entities connect.

## The mental model

```
   Customer  ────places────►  Order  ────contains────►  Product
   (entity)                  (entity)                  (entity)
   email                     order_ts                  name
   country                   status                    price
   (attributes)              (attributes)              (attributes)
```

This diagram is called an **ER diagram** (entity-relationship). Before you write any SQL, sketch this. It catches design mistakes that take days to fix later.

## Cardinality — how many of each side

Every relationship has a cardinality. There are exactly four shapes:

| Shape | Example |
|---|---|
| one-to-one | A user has one profile |
| one-to-many | A customer places many orders |
| many-to-one | Many orders go to one store |
| many-to-many | An order contains many products, a product appears in many orders |

Many-to-many always becomes a third table in the physical model. There is no other way to represent it in a relational database. For order-product, that third table is usually called `order_items` or `order_lines`.

## Working through it: Pebble & Co

Look at [sample-project/raw/](../sample-project/raw/). The CSV files there are the raw entities:

- `customers.csv` — customer entity
- `products.csv` — product entity
- `stores.csv` — store entity
- `orders.csv` — order entity (a header)
- `order_items.csv` — the many-to-many bridge between orders and products

Open `orders.csv`. The columns `customer_id` and `store_id` are foreign keys — pointers to other entities. That's what makes the relationship physical.

## A relationship is not always obvious

Some relationships are implicit. A `country` column on `customers.csv` is, strictly, a relationship to a Country entity. You may or may not promote that to a real table — it depends on whether you need country attributes (population, region, currency) or just the string. Modelling is full of judgement calls like this.

The rule of thumb: **promote to a table when you have more than one attribute about it, or when you need to query by it.**

## Common pitfalls

- Forgetting that many-to-many always needs a bridge table. If your model has a single line between two `*-to-many` ends, you have a bug.
- Treating every flag and string as a separate entity. A `status` column with five values does not need a `dim_status` table.
- Sketching ER diagrams in software when paper or ASCII is faster. The point is to think, not to render.

## What's next

How to take an ER diagram and split it into tables so updates stay consistent: normalization.

→ [03-normalization.md](03-normalization.md)
