"""
load_mysql.py

Creates the `indian_elections` MySQL database (via sql/schema.sql) and
bulk-loads the raw CSVs into it using pandas + SQLAlchemy.

Requirements:
    pip install pandas sqlalchemy pymysql

Usage:
    python3 load_mysql.py \\
        --host localhost --port 3306 --user root --password secret \\
        --raw ../data/raw --schema ../sql/schema.sql
"""
import argparse
import subprocess
import sys

import pandas as pd
from sqlalchemy import create_engine, text


def run_schema(host, port, user, password, schema_path):
    """Applies schema.sql via the mysql CLI client (handles multi-statement DDL
    more reliably than SQLAlchemy's execute for CREATE DATABASE + USE)."""
    cmd = ["mysql", f"-h{host}", f"-P{port}", f"-u{user}"]
    if password:
        cmd.append(f"-p{password}")
    with open(schema_path, "rb") as f:
        result = subprocess.run(cmd, stdin=f, capture_output=True)
    if result.returncode != 0:
        print(result.stderr.decode(), file=sys.stderr)
        raise RuntimeError("Failed to apply schema.sql via the mysql CLI. "
                            "Ensure the `mysql` client is installed and reachable, "
                            "or apply sql/schema.sql manually first.")


def load_tables(engine, raw_dir):
    # Order matters: parents before children, to satisfy foreign keys.
    tables = [
        ("states", "states.csv"),
        ("elections", "elections.csv"),
        ("parties", "parties.csv"),
        ("constituencies", "constituencies.csv"),
        ("turnout", "turnout.csv"),
        ("candidates", "candidates.csv"),
    ]
    for table, filename in tables:
        df = pd.read_csv(f"{raw_dir}/{filename}")
        df.to_sql(table, engine, if_exists="append", index=False, chunksize=2000)
        print(f"Loaded {len(df)} rows into `{table}`")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--port", default="3306")
    parser.add_argument("--user", default="root")
    parser.add_argument("--password", default="")
    parser.add_argument("--raw", default="../data/raw")
    parser.add_argument("--schema", default="../sql/schema.sql")
    parser.add_argument("--skip-schema", action="store_true",
                         help="Skip running schema.sql (use if you already applied it manually)")
    args = parser.parse_args()

    if not args.skip_schema:
        print("Applying schema.sql ...")
        run_schema(args.host, args.port, args.user, args.password, args.schema)

    conn_str = f"mysql+pymysql://{args.user}:{args.password}@{args.host}:{args.port}/indian_elections"
    engine = create_engine(conn_str)

    with engine.connect() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))

    load_tables(engine, args.raw)

    with engine.connect() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))

    print("Done. Database `indian_elections` is ready to query.")


if __name__ == "__main__":
    main()
