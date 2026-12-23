-- Multi-select tech questions, unpivoted to one row per respondent, category and tool.
-- Answers are semicolon-separated in the source.
CREATE OR REPLACE TABLE respondent_tech AS
WITH answers AS (
    SELECT CAST(ResponseId AS INTEGER) AS response_id, 'Language' AS category, LanguagesHaveWorkedWith AS picks FROM raw
    UNION ALL
    SELECT CAST(ResponseId AS INTEGER), 'Database', DatabasesHaveWorkedWith FROM raw
    UNION ALL
    SELECT CAST(ResponseId AS INTEGER), 'Cloud and tooling', CloudPlatHaveWorkedWith FROM raw
    UNION ALL
    SELECT CAST(ResponseId AS INTEGER), 'LLM vendor', LLMHaveWorkedWith FROM raw
),
exploded AS (
    SELECT response_id, category, trim(unnest(string_split(picks, ';'))) AS tech
    FROM answers
    WHERE picks IS NOT NULL AND picks <> 'NA'
)
SELECT DISTINCT response_id, category, tech
FROM exploded
WHERE tech <> '';
