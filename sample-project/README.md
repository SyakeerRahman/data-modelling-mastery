# sample-project — Retail warehouse in DuckDB

A tiny retail company called **Pebble & Co** sells home goods through two stores. This project takes their raw operational CSVs and shapes them into:

1. A **staging** layer (lightly cleaned, 1:1 with source).
2. A **mart** layer (star schema: `fact_orders`, `dim_customer`, `dim_product`, `dim_store`, `dim_date`).

Every lab in the three tiers builds on this dataset.

## Why DuckDB

It is a single binary, runs in-process, reads CSVs natively, speaks standard SQL, and behaves like a real columnar warehouse. No server, no Docker, no cloud. You can do real modelling work on a laptop in seconds.

## Setup

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

On macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run the whole pipeline

```bash
python run.py
```

This will:
1. Create `warehouse.duckdb` in this folder.
2. Load the CSVs from `raw/` into the `raw` schema.
3. Build the `staging` schema from `sql/staging/*.sql`.
4. Build the `marts` schema from `sql/marts/*.sql`.
5. Print row counts.

## Run just one layer

```bash
python run.py --layer staging
python run.py --layer marts
```

## Open a SQL shell

```bash
python -c "import duckdb; duckdb.connect('warehouse.duckdb').sql('SHOW TABLES').show()"
```

Or use the DuckDB CLI directly:

```bash
duckdb warehouse.duckdb
```

## Layout

```
sample-project/
├── raw/                       Source CSVs (orders, customers, products, stores)
├── sql/
│   ├── staging/               stg_*.sql — light cleaning
│   └── marts/                 fact_*.sql, dim_*.sql — star schema
├── tests/                     Integrity tests (pytest)
├── run.py                     Pipeline runner
├── requirements.txt
└── warehouse.duckdb           Generated on first run (gitignored)
```

## Run the tests

```bash
pytest tests/
```

## Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: duckdb` | You forgot to activate the venv. |
| `warehouse.duckdb is locked` | Close any other process / shell holding it open. |
| Row counts look wrong after editing SQL | Delete `warehouse.duckdb` and rerun. The runner appends; it does not migrate. |
