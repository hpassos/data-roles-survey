-- Aggregated tables for the dashboard. Every share carries its base (base_n):
-- the respondents in that group who answered the question.

-- Each respondent counts in their role group and in 'All respondents'.
CREATE OR REPLACE TABLE respondent_groups AS
SELECT response_id, role_group FROM respondents WHERE role_group IS NOT NULL
UNION ALL
SELECT response_id, 'All respondents' FROM respondents;

CREATE OR REPLACE TABLE mart_work_setting AS
WITH counts AS (
    SELECT g.role_group, r.work_setting, count(*) AS n
    FROM respondent_groups g
    JOIN respondents r USING (response_id)
    WHERE r.work_setting IS NOT NULL
    GROUP BY ALL
)
SELECT
    role_group,
    work_setting,
    n,
    sum(n) OVER (PARTITION BY role_group) AS base_n,
    n / sum(n) OVER (PARTITION BY role_group) AS share
FROM counts;

CREATE OR REPLACE TABLE mart_tech_share AS
WITH answered AS (
    SELECT DISTINCT response_id, category FROM respondent_tech
),
base AS (
    SELECT g.role_group, a.category, count(*) AS base_n
    FROM respondent_groups g
    JOIN answered a USING (response_id)
    GROUP BY ALL
),
users AS (
    SELECT g.role_group, t.category, t.tech, count(*) AS n
    FROM respondent_groups g
    JOIN respondent_tech t USING (response_id)
    GROUP BY ALL
)
SELECT
    u.role_group,
    u.category,
    u.tech,
    u.n,
    b.base_n,
    u.n / b.base_n AS share,
    rank() OVER (PARTITION BY u.role_group, u.category ORDER BY u.n DESC) AS rank_in_group
FROM users u
JOIN base b USING (role_group, category);

CREATE OR REPLACE TABLE mart_comp AS
SELECT
    g.role_group,
    count(*)                         AS n,
    quantile_cont(r.comp_usd, 0.25)  AS p25_usd,
    quantile_cont(r.comp_usd, 0.50)  AS median_usd,
    quantile_cont(r.comp_usd, 0.75)  AS p75_usd
FROM respondent_groups g
JOIN respondents r USING (response_id)
WHERE r.comp_usd IS NOT NULL
GROUP BY ALL;

CREATE OR REPLACE TABLE mart_ai_use AS
WITH counts AS (
    SELECT g.role_group, r.ai_use_level, count(*) AS n
    FROM respondent_groups g
    JOIN respondents r USING (response_id)
    WHERE r.ai_use_level IS NOT NULL
    GROUP BY ALL
)
SELECT
    role_group,
    ai_use_level,
    n,
    sum(n) OVER (PARTITION BY role_group) AS base_n,
    n / sum(n) OVER (PARTITION BY role_group) AS share
FROM counts;

-- Each group's tool shares next to the same tool among all respondents.
-- gap_pp > 0 means the tool is more common in that group than overall.
CREATE OR REPLACE TABLE mart_tech_vs_all AS
SELECT
    g.role_group,
    g.category,
    g.tech,
    g.n,
    g.base_n,
    g.share,
    a.share                    AS share_all,
    a.base_n                   AS base_n_all,
    (g.share - a.share) * 100  AS gap_pp,
    g.rank_in_group,
    -- Package managers and build tools are left out of the "tools" view: they say little about the job.
    NOT (
        g.tech LIKE 'Other%'
        OR (g.category = 'Cloud and tooling' AND g.tech IN (
            'npm', 'pip', 'uv', 'pnpm', 'Yarn', 'Bun', 'Vite', 'Webpack', 'Homebrew', 'APT', 'Winget',
            'Chocolatey', 'Pacman', 'Nix', 'NuGet', 'Cargo', 'Maven', 'Gradle', 'Composer', 'Poetry',
            'Conda', 'RubyGems / Bundler', 'Make', 'CMake', 'Ninja', 'MSBuild', 'Bazel'))
    ) AS in_tools_view
FROM mart_tech_share g
JOIN mart_tech_share a
  ON a.role_group = 'All respondents' AND a.category = g.category AND a.tech = g.tech
WHERE g.role_group <> 'All respondents';

-- Pay split by market: the US pays far more than the rest of the sample,
-- so one global median would mostly reflect the country mix.
CREATE OR REPLACE TABLE mart_comp_market AS
SELECT
    g.role_group,
    CASE WHEN r.country = 'United States of America' THEN 'United States' ELSE 'Outside the US' END AS market,
    count(*)                         AS n,
    quantile_cont(r.comp_usd, 0.25)  AS p25_usd,
    quantile_cont(r.comp_usd, 0.50)  AS median_usd,
    quantile_cont(r.comp_usd, 0.75)  AS p75_usd
FROM respondent_groups g
JOIN respondents r USING (response_id)
WHERE r.comp_usd IS NOT NULL AND r.country IS NOT NULL
GROUP BY ALL;

-- Respondents per group, for headers ("426 data engineers among 30,903 respondents").
CREATE OR REPLACE TABLE mart_role_counts AS
SELECT role_group, count(*) AS n
FROM respondent_groups
GROUP BY ALL;
