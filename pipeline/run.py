"""Pipeline entry point: extract, transform, check, export.

Usage:
    python -m pipeline.run                 # full run on the 2026 survey
    python -m pipeline.run --skip-download # reuse data/raw as it is
    python -m pipeline.run --input path.csv --output out_dir
"""
import argparse
import sys
from pathlib import Path

import duckdb

from pipeline import checks, extract, transform
from pipeline.config import DB_PATH, EXPORTS, OUTPUT_DIR, RESPONSES_FILE


def export(con: duckdb.DuckDBPyConnection, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for table in EXPORTS:
        dest = out_dir / f"{table}.csv"
        con.execute(f"COPY {table} TO '{dest.as_posix()}' (HEADER, DELIMITER ',')")
        n = con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        print(f"export: {dest.name} ({n} rows)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--skip-download", action="store_true")
    parser.add_argument("--input", type=Path, default=RESPONSES_FILE)
    parser.add_argument("--output", type=Path, default=OUTPUT_DIR)
    parser.add_argument("--db", default=str(DB_PATH), help="DuckDB file, or :memory:")
    args = parser.parse_args(argv)

    if not args.skip_download and args.input == RESPONSES_FILE:
        extract.run()

    con = duckdb.connect(args.db)
    rows = transform.load_raw(con, args.input)
    print(f"transform: loaded {rows} responses")
    for name in transform.run_models(con):
        print(f"transform: ran {name}")

    failed = checks.run(con)
    if failed:
        print(f"stopped: {len(failed)} check(s) failed, nothing exported", file=sys.stderr)
        return 1

    export(con, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
