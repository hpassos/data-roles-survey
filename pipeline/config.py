"""Paths and source settings for the pipeline."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
OUTPUT_DIR = ROOT / "output"
SQL_DIR = ROOT / "sql"
DB_PATH = ROOT / "data" / "survey.duckdb"

SURVEY_YEAR = 2026
_BASE = "https://github.com/StackExchange/Survey/raw/refs/heads/main/packages/archive/2026"

# sha256 values are the Git LFS object ids published in the StackExchange/Survey repo.
SOURCES = {
    "survey_results_public.csv": {
        "url": f"{_BASE}/survey_results_public.csv",
        "sha256": "ad520b4d5d71f240141e63f0d6f81a3b1898cbdc69efe9ea985496533b15fc2c",
    },
    "survey_results_schema.csv": {
        "url": f"{_BASE}/survey_results_schema.csv",
        "sha256": "0892967cacdac5cdd1a7668de6f5edd8947bcc0ab204b7ec3e2d81084eb00b63",
    },
}

RESPONSES_FILE = RAW_DIR / "survey_results_public.csv"

# Tables written to output/ as CSV for Tableau.
EXPORTS = [
    "respondents",
    "mart_work_setting",
    "mart_tech_share",
    "mart_tech_vs_all",
    "mart_comp",
    "mart_comp_market",
    "mart_ai_use",
    "mart_role_counts",
]
