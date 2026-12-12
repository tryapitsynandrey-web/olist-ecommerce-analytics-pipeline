"""Command line: python -m src.pipeline [--data-dir DIR]."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import psycopg2

from src.core.config import connection_params
from src.pipeline.run import DEFAULT_DATA_DIR, run_pipeline


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the olist schema in PostgreSQL.")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR, help="folder with the Olist CSVs")
    args = parser.parse_args(argv)

    params = connection_params()
    try:
        conn = psycopg2.connect(**params)
    except psycopg2.OperationalError as exc:
        print(f"Cannot connect to PostgreSQL at {params['host']}:{params['port']}/{params['dbname']}: {exc}")
        print("Start it with: docker compose up -d --wait")
        return 3
    try:
        return run_pipeline(conn, args.data_dir)
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
