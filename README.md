# Data roles in the 2026 Stack Overflow Developer Survey

A small, tested data pipeline that turns the raw 2026 Stack Overflow Developer Survey (30,903 responses) into analysis-ready tables for a Tableau dashboard. The image below is the dashboard mock; the Tableau Public version is in progress.

![Dashboard mock](design/mock.png)

## What the data says

Data engineers in this sample (426 respondents):

- **Work setting:** 37% work fully remote. Among data roles, that is the highest share; data scientists and data analysts sit at 24% and 23%.
- **Pay:** the median is $168k in the US and $73k elsewhere (employed respondents, n = 69 and 147). A single global median ($91k) would mostly describe the country mix, so pay is split at the US.
- **AI at work:** 31% use AI agents or automated workflows, against 26% of all respondents. AI/ML engineers lead at 46%.
- **Tools:** the ones that set data engineers apart are Databricks SQL (33% vs 4% of all respondents), DuckDB (29% vs 6%), Snowflake (24% vs 5%), Terraform (34% vs 19%) and AWS (54% vs 42%). Python (90%) and SQL (86%) are near universal.

The sample is self-selected and unweighted: these shares describe the people who answered, not every developer. Each share uses the respondents who answered that question.

## Pipeline

```
extract    download the CSVs from StackExchange/Survey, verify the sha256 against the Git LFS ids
transform  DuckDB SQL models, run in order:
             01_respondents      one clean row per respondent (role groups, work setting, pay, AI use)
             02_respondent_tech  multi-select tech answers unpivoted to one row per pick
             03_marts            aggregated tables, every share with its base n
check      9 data quality checks (row counts, uniqueness, accepted values, ranges, shares add up)
export     CSVs in output/ for Tableau; nothing is exported if a check fails
```

Cleaning rules worth knowing:

- **Missing answers:** the survey writes them as the string `NA`; they become NULL.
- **Pay:** kept only for employed respondents, between $1k and $1M a year in USD.
- **AI use:** recorded as the highest level each respondent reported (agents, coding assistants, chat tools, none).
- **Tools:** package managers and build tools (npm, pip, uv, Make…) are left out of the tools comparison.

## Run it

```sh
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt   # Windows; use .venv/bin on macOS/Linux
python -m pipeline.run                          # downloads ~122 MB once, then runs in a few seconds
pytest -q                                       # 13 tests on a hand-made sample, also run in CI
python design/make_mock.py "Data scientist"     # re-render the mock for another role
```

## Data and license

Source: [Stack Overflow Developer Survey 2026](https://survey.stackoverflow.co/2026), released under the [Open Database License (ODbL)](https://opendatacommons.org/licenses/odbl/1-0/). The tables in `output/` are derived from it and carry the same license.

Built by Hugo Passos.
