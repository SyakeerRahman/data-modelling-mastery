"""Build the Pebble & Co warehouse from raw CSVs."""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb

ROOT = Path(__file__).parent
RAW_DIR = ROOT / "raw"
SQL_DIR = ROOT / "sql"
DB_PATH = ROOT / "warehouse.duckdb"


def load_raw(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    for csv in sorted(RAW_DIR.glob("*.csv")):
        table = f"raw.{csv.stem}"
        con.execute(f"DROP TABLE IF EXISTS {table}")
        con.execute(
            f"CREATE TABLE {table} AS "
            f"SELECT * FROM read_csv_auto('{csv.as_posix()}', header=true)"
        )
        print(f"  loaded {table}")


def run_layer(con: duckdb.DuckDBPyConnection, layer: str) -> None:
    schema = layer
    con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
    for sql in sorted((SQL_DIR / layer).glob("*.sql")):
        body = sql.read_text(encoding="utf-8")
        name = sql.stem
        con.execute(f"DROP TABLE IF EXISTS {schema}.{name}")
        con.execute(f"CREATE TABLE {schema}.{name} AS {body}")
        print(f"  built {schema}.{name}")


def print_counts(con: duckdb.DuckDBPyConnection) -> None:
    rows = con.execute(
        "SELECT table_schema, table_name FROM information_schema.tables "
        "WHERE table_schema IN ('raw','staging','marts') "
        "ORDER BY table_schema, table_name"
    ).fetchall()
    print("\nRow counts:")
    for schema, name in rows:
        n = con.execute(f"SELECT COUNT(*) FROM {schema}.{name}").fetchone()[0]
        print(f"  {schema}.{name:<28} {n:>8}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--layer",
        choices=["raw", "staging", "marts", "all"],
        default="all",
    )
    args = parser.parse_args()

    con = duckdb.connect(str(DB_PATH))
    try:
        if args.layer in ("raw", "all"):
            print("Loading raw/")
            load_raw(con)
        if args.layer in ("staging", "all"):
            print("Building staging/")
            run_layer(con, "staging")
        if args.layer in ("marts", "all"):
            print("Building marts/")
            run_layer(con, "marts")
        print_counts(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
