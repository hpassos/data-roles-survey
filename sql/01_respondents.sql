-- One clean row per respondent. Expects a relation named `raw` (all columns as VARCHAR).
-- The survey writes missing answers as the string 'NA'.
CREATE OR REPLACE TABLE respondents AS
WITH src AS (
    SELECT
        CAST(ResponseId AS INTEGER)                           AS response_id,
        NULLIF(Role, 'NA')                                    AS role,
        NULLIF(WorkSetting, 'NA')                             AS work_setting_raw,
        NULLIF(Employment, 'NA')                              AS employment,
        NULLIF(Country, 'NA')                                 AS country,
        TRY_CAST(NULLIF(ConvertedCompYearly, 'NA') AS DOUBLE) AS comp_usd_raw,
        TRY_CAST(NULLIF(WorkExp, 'NA') AS INTEGER)            AS work_exp_years,
        NULLIF(OrgSize, 'NA')                                 AS org_size,
        NULLIF(AISelect, 'NA')                                AS ai_select,
        NULLIF(AIDaily, 'NA')                                 AS ai_daily
    FROM raw
)
SELECT
    response_id,
    role,
    CASE
        WHEN role = 'Data engineer'            THEN 'Data engineer'
        WHEN role = 'Data scientist'           THEN 'Data scientist'
        WHEN role = 'Data or business analyst' THEN 'Data analyst'
        WHEN role = 'AI/ML engineer'           THEN 'AI/ML engineer'
        WHEN role LIKE 'Developer,%' OR role = 'Software engineer' THEN 'Software developer'
        WHEN role IS NULL                      THEN NULL
        ELSE 'Other role'
    END AS role_group,
    CASE
        WHEN work_setting_raw = 'Remote'            THEN 'Remote'
        WHEN work_setting_raw LIKE 'Hybrid%'        THEN 'Hybrid'
        WHEN work_setting_raw LIKE 'Your choice%'   THEN 'Flexible'
        WHEN work_setting_raw = 'In-person'         THEN 'In-person'
    END AS work_setting,
    employment,
    country,
    -- Pay is kept only for employed respondents and inside a plausible yearly range in USD.
    CASE
        WHEN employment = 'Employed' AND comp_usd_raw BETWEEN 1000 AND 1000000 THEN comp_usd_raw
    END AS comp_usd,
    work_exp_years,
    CASE
        WHEN work_exp_years IS NULL THEN NULL
        WHEN work_exp_years <= 2  THEN '0-2 years'
        WHEN work_exp_years <= 5  THEN '3-5 years'
        WHEN work_exp_years <= 10 THEN '6-10 years'
        WHEN work_exp_years <= 20 THEN '11-20 years'
        ELSE '21+ years'
    END AS experience_band,
    org_size,
    -- Highest level of AI use the respondent reported.
    CASE
        WHEN ai_select IS NULL                                    THEN NULL
        WHEN ai_select LIKE '%AI agents or automated workflows%'  THEN 'Agents or automated workflows'
        WHEN ai_select LIKE '%AI coding assistants%'              THEN 'Coding assistants'
        WHEN ai_select LIKE '%chat tools%' OR ai_select LIKE '%Internal AI tools%' THEN 'Chat or internal tools only'
        ELSE 'No AI tools'
    END AS ai_use_level,
    ai_daily
FROM src;
