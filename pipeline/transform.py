"""Run the SQL models in order on a DuckDB connection."""
from pathlib import Path

import duckdb

from pipeline.config import SQL_DIR


def load_raw(con: duckdb.DuckDBPyConnection, csv_path: Path) -> int:
    """Expose the source CSV as the `raw` table, every column as text."""
    con.execute(
        "CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv(?, all_varchar = true, header = true)",
        [str(csv_path)],
    )
    return con.execute("SELECT count(*) FROM raw").fetchone()[0]


def run_models(con: duckdb.DuckDBPyConnection, sql_dir: Path = SQL_DIR) -> list[str]:
    ran = []
    for path in sorted(sql_dir.glob("*.sql")):
        con.execute(path.read_text(encoding="utf-8"))
        ran.append(path.name)
    return ran
