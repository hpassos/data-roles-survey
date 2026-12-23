"""Data quality checks. Each check is a SQL query that must return zero rows."""
import duckdb

ROLE_GROUPS = (
    "'Data engineer','Data scientist','Data analyst','AI/ML engineer',"
    "'Software developer','Other role'"
)

CHECKS = {
    "one respondent row per source row":
        "SELECT 1 WHERE (SELECT count(*) FROM respondents) <> (SELECT count(*) FROM raw)",
    "response_id is unique and not null":
        "SELECT response_id FROM respondents GROUP BY 1 HAVING count(*) > 1 OR response_id IS NULL",
    "role_group uses known values":
        f"SELECT role_group FROM respondents WHERE role_group IS NOT NULL AND role_group NOT IN ({ROLE_GROUPS})",
    "every answered work setting is mapped":
        "SELECT r.response_id FROM respondents r JOIN raw w ON CAST(w.ResponseId AS INTEGER) = r.response_id "
        "WHERE w.WorkSetting <> 'NA' AND r.work_setting IS NULL",
    "pay is inside the kept range":
        "SELECT comp_usd FROM respondents WHERE comp_usd IS NOT NULL AND comp_usd NOT BETWEEN 1000 AND 1000000",
    "no duplicate tech picks":
        "SELECT response_id, category, tech FROM respondent_tech GROUP BY ALL HAVING count(*) > 1",
    "shares are between 0 and 1":
        "SELECT share FROM mart_tech_share WHERE share NOT BETWEEN 0 AND 1 "
        "UNION ALL SELECT share FROM mart_work_setting WHERE share NOT BETWEEN 0 AND 1 "
        "UNION ALL SELECT share FROM mart_ai_use WHERE share NOT BETWEEN 0 AND 1",
    "work setting shares add up to 1 per group":
        "SELECT role_group FROM mart_work_setting GROUP BY 1 HAVING abs(sum(share) - 1) > 1e-9",
    "pay quartiles are ordered":
        "SELECT role_group FROM mart_comp WHERE NOT (p25_usd <= median_usd AND median_usd <= p75_usd) "
        "UNION ALL SELECT role_group FROM mart_comp_market WHERE NOT (p25_usd <= median_usd AND median_usd <= p75_usd)",
}


def run(con: duckdb.DuckDBPyConnection) -> list[str]:
    """Return the names of failed checks (empty list when all pass)."""
    failed = []
    for name, sql in CHECKS.items():
        rows = con.execute(sql).fetchall()
        status = "ok" if not rows else f"FAIL ({len(rows)} rows)"
        print(f"check: {name}: {status}")
        if rows:
            failed.append(name)
    return failed
