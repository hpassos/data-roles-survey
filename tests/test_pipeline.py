"""Pipeline tests on a small hand-made sample that mirrors the survey's format."""
import csv
from pathlib import Path

import duckdb
import pytest

from pipeline import checks, run, transform
from pipeline.config import EXPORTS

COLUMNS = [
    "ResponseId", "Role", "WorkSetting", "Employment", "Country", "ConvertedCompYearly",
    "WorkExp", "OrgSize", "AISelect", "AIDaily", "LanguagesHaveWorkedWith",
    "DatabasesHaveWorkedWith", "CloudPlatHaveWorkedWith", "LLMHaveWorkedWith",
]

ROWS = [
    # Data engineer, remote, paid in range, uses agents.
    ["1", "Data engineer", "Remote", "Employed", "Brazil", "90000", "8", "100 to 499 employees",
     "AI agents or automated workflows;General-purpose AI chat tools", "1-2 hours/day",
     "Python;SQL", "PostgreSQL", "Amazon Web Services (AWS);Docker / Docker Compose;pip", "Anthropic"],
    # Analyst with pay below the kept range, no AI.
    ["2", "Data or business analyst", "Hybrid (some remote, leans heavy to in-person)", "Employed", "India", "500", "1",
     "NA", "I don’t use AI tools", "NA", "Python", "NA", "NA", "NA"],
    # Contractor: pay is dropped because only employed respondents are kept; duplicate pick.
    ["3", "Developer, back-end", "Your choice (very flexible, you can come in when you want or just as needed)",
     "Independent contractor, freelancer, or self-employed", "Germany", "120000", "25", "NA",
     "AI coding assistants or coding agents", "4+ hours/day", "JavaScript;Python;Python", "NA", "NA", "NA"],
    # Everything missing.
    ["4", "NA", "NA", "NA", "NA", "NA", "NA", "NA", "NA", "NA", "NA", "NA", "NA", "NA"],
    # Student: grouped as other role.
    ["5", "Student", "In-person", "Student", "Brazil", "NA", "NA", "NA",
     "General-purpose AI chat tools", "NA", "NA", "NA", "NA", "NA"],
    # Second data engineer.
    ["6", "Data engineer", "Hybrid (some in-person, leans heavy to flexibility)", "Employed", "Canada", "110000", "4",
     "NA", "AI coding assistants or coding agents;General-purpose AI chat tools", "NA",
     "SQL", "NA", "NA", "NA"],
]


@pytest.fixture()
def sample_csv(tmp_path: Path) -> Path:
    path = tmp_path / "sample.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(COLUMNS)
        writer.writerows(ROWS)
    return path


@pytest.fixture()
def con(sample_csv: Path):
    con = duckdb.connect(":memory:")
    transform.load_raw(con, sample_csv)
    transform.run_models(con)
    yield con
    con.close()


def one(con, sql):
    return con.execute(sql).fetchone()


def test_role_and_work_setting_mapping(con):
    got = dict(con.execute("SELECT response_id, role_group || '|' || coalesce(work_setting, '-') FROM respondents").fetchall())
    assert got == {
        1: "Data engineer|Remote",
        2: "Data analyst|Hybrid",
        3: "Software developer|Flexible",
        4: None,  # role_group is NULL, so the concatenation is NULL
        5: "Other role|In-person",
        6: "Data engineer|Hybrid",
    }


def test_pay_kept_only_for_employed_in_range(con):
    got = dict(con.execute("SELECT response_id, comp_usd FROM respondents").fetchall())
    assert got[1] == 90000
    assert got[2] is None  # below 1,000 USD
    assert got[3] is None  # contractor
    assert got[6] == 110000


def test_experience_band_and_ai_level(con):
    got = {r[0]: (r[1], r[2]) for r in con.execute(
        "SELECT response_id, experience_band, ai_use_level FROM respondents").fetchall()}
    assert got[1] == ("6-10 years", "Agents or automated workflows")
    assert got[2] == ("0-2 years", "No AI tools")
    assert got[3] == ("21+ years", "Coding assistants")
    assert got[5] == (None, "Chat or internal tools only")


def test_multi_select_is_split_and_deduplicated(con):
    picks = con.execute(
        "SELECT tech FROM respondent_tech WHERE response_id = 3 AND category = 'Language' ORDER BY tech").fetchall()
    assert picks == [("JavaScript",), ("Python",)]


def test_tech_share_uses_answered_base(con):
    # Rows 1, 2, 3 and 6 answered the language question; 1, 2 and 3 picked Python.
    n, base_n, share = one(con, """
        SELECT n, base_n, share FROM mart_tech_share
        WHERE role_group = 'All respondents' AND category = 'Language' AND tech = 'Python'""")
    assert (n, base_n) == (3, 4)
    assert share == pytest.approx(0.75)


def test_work_setting_shares_for_data_engineers(con):
    got = dict(con.execute(
        "SELECT work_setting, share FROM mart_work_setting WHERE role_group = 'Data engineer'").fetchall())
    assert got == {"Remote": 0.5, "Hybrid": 0.5}


def test_pay_median(con):
    n, median = one(con, "SELECT n, median_usd FROM mart_comp WHERE role_group = 'Data engineer'")
    assert (n, median) == (2, 100000)


def test_gap_against_all_respondents(con):
    gap = one(con, """
        SELECT gap_pp FROM mart_tech_vs_all
        WHERE role_group = 'Data engineer' AND category = 'Language' AND tech = 'SQL'""")[0]
    # Data engineers: 2 of 2 used SQL. All respondents: 2 of 4.
    assert gap == pytest.approx(50.0)


def test_quality_checks_pass(con):
    assert checks.run(con) == []


def test_end_to_end_writes_every_export(sample_csv, tmp_path):
    out = tmp_path / "out"
    assert run.main(["--input", str(sample_csv), "--output", str(out), "--db", ":memory:"]) == 0
    assert sorted(p.stem for p in out.glob("*.csv")) == sorted(EXPORTS)


def test_package_managers_left_out_of_tools_view(con):
    got = dict(con.execute("""
        SELECT tech, in_tools_view FROM mart_tech_vs_all
        WHERE role_group = 'Data engineer' AND category = 'Cloud and tooling'""").fetchall())
    assert got == {"Amazon Web Services (AWS)": True, "Docker / Docker Compose": True, "pip": False}


def test_pay_by_market(con):
    got = {r[0]: (r[1], r[2]) for r in con.execute(
        "SELECT market, n, median_usd FROM mart_comp_market WHERE role_group = 'Data engineer'").fetchall()}
    # Both data engineers in the sample live outside the US (Brazil and Canada).
    assert got == {"Outside the US": (2, 100000)}


def test_role_counts(con):
    got = dict(con.execute("SELECT role_group, n FROM mart_role_counts").fetchall())
    assert got["All respondents"] == 6
    assert got["Data engineer"] == 2
