# Roadmap: nasdaq-premarket-pipeline

Reflects what is true and known today. Updated in the same commit as the work it describes.

Last update: 2026-12-31

## How to read this file

- **Decided**: written in an ADR, backed by a test or by data
- **Constraint**: imposed by the goal of the project (built on these tools)
- **To decide**: chosen at the start of the phase that needs it, then written in an ADR. Candidates listed here are only leads

## Goal

A **daily brief, every trading day, before the US open** (15:30 Paris, 14:30 during the DST gap weeks), built like a company data platform:

- predicted morning range on Nasdaq 100 futures (NQ)
- nearby round levels
- macro events of the day
- what the Fed (and later large companies) published

Each phase must stand on its own, so the project has value before it is finished.

## Current state

What exists in the repo today:

| Area | What is there |
| --- | --- |
| Local infra | Postgres 18 with Docker Compose, named volume |
| Data exploration | Notebooks 01, 02, 03: sessions, volume, target, rolls, long format, keys, calendar |
| Code quality | ruff rules in `pyproject.toml`, SQLFluff for the dbt models (`bigquery` dialect, `jinja` templater), pre-commit hooks for both, GitHub Actions CI (pre-commit, `nbstripout --verify`, mypy, pytest), green badge |
| Infrastructure as code | `infra/terraform/`: versions, variables, google provider, 6 APIs (Storage, BigQuery, Billing Budgets, Cloud Resource Manager, IAM, IAM Credentials), landing bucket, 6 BigQuery datasets, table `bronze.databento_ohlcv_1m` (explicit schema, all columns `REQUIRED`, partitioned by day on `session_date`), 2 € monthly budget alert, service account `loader` with 4 least privilege roles (create and read in the landing bucket, BigQuery jobs on the project, data editor on `bronze`), my user allowed to impersonate `loader` (`serviceAccountTokenCreator` on the service account, e-mail in `terraform.tfvars`). State in the GCS bucket `nasdaq-premarket-pipeline-tfstate` (versioned, created by hand), shared by both machines |
| Python package | `src/market_pipeline/`: `sessions.py` (`validate_session_date`, the only date check, shared by all modules, refuses a `datetime` and any non date; `apply_session_date`, adds the `session_date` column, rejects an index that is not a `DatetimeIndex`; `get_session_bounds`, start and end of a session; `get_session_dates`, list of sessions between two dates, both included, from the `CME Globex Equity` calendar; `get_expected_bar_count`, minutes between open and close in the same calendar, short sessions included; `is_complete_session`, at least 99 % of the expected bars), `extraction.py` (`get_session_cost` and `get_session_candles` for one session, client received as a parameter, run on the real API: one session costs about $0.005), `landing.py` (`build_landing_path`, path from ADR 0006; `upload_to_landing`, DataFrame to Parquet bytes in memory then `upload_from_string`, client received as a parameter; `is_already_uploaded`, `blob.exists()` on the landing path; `read_blob_from_landing`, downloads the bytes and rebuilds the DataFrame with `io.BytesIO`, index `ts_event` and UTC time zone kept), `bronze.py` (`build_address`, partition id `dataset.table$YYYYMMDD` with `strftime`; `load_to_bronze`, `load_table_from_dataframe` on the partition with `WRITE_TRUNCATE` and the schema read from the table with `get_table`, waits with `job.result()`, no `try/except`, client received as a parameter), types checked by mypy with `pandas-stubs`, built with `uv_build`, installed in editable mode by `uv sync` |
| Scripts | `scripts/upload_to_landing_session.py`: one function per client (Databento key from `.env`, GCS as `loader` through impersonation), builds the landing path before paying, skips the session with exit code 0 if the file is already in `landing` (no Databento call), stops with exit code 1 if the cost is above a maximum, for each session between `start_date` and `end_date` (command line arguments, `YYYY-MM-DD`) downloads it, stops with exit code 1 and uploads nothing if the session is incomplete, otherwise uploads it to `landing`, prints cost, bar count and `gs://` path. `SCHEMA` imported from `extraction.py`. Code in `main()` behind `if __name__ == "__main__"`. `scripts/load_to_bronze_session.py`: GCS and BigQuery clients as `loader`, for each session between `start_date` and `end_date` (command line arguments, `YYYY-MM-DD`) reads `landing`, adds `session_date`, loads the bronze partition, prints row counts; a missing file raises `NotFound` |
| Tests | pytest, `tests/test_sessions.py`: 3 `session_date` cases with `parametrize` (Tue 16:59 NY to Nov 17, Tue 18:00 to Nov 18, Sun 18:00 to Nov 23), and a wrong index raises `TypeError`; `get_session_bounds` in winter and summer time, a string and a `datetime` raise `TypeError`; `get_session_dates` skips a weekend and Christmas; `get_expected_bar_count` on a full session and two short ones; `is_complete_session` with 0, 1, 60 and 1,380 missing bars. `tests/test_extraction.py`: both Databento requests checked with a fake client (`Mock`), no network, no key. `tests/test_landing.py`: path for Dec 17 and Jan 5 (zero padded), a string and a `datetime` raise `TypeError`, upload checked with a fake GCS client (bucket name, path, bytes start with `PAR1`), `is_already_uploaded` with `parametrize` on a fake blob answering `True` and `False`, `read_blob_from_landing` round trip compared with `assert_frame_equal` (`check_freq=False`). `tests/test_bronze.py`: partition id for Dec 17 and Jan 5 (zero padded), a string and a `datetime` raise `TypeError`; `load_to_bronze` with a fake BigQuery client: partition id, `WRITE_TRUNCATE`, table schema passed to the job, `result()` called once. Run in CI after mypy |
| dbt | `dbt_market/`: dbt Core 1.12 with the BigQuery adapter, profile outside the repo (`~/.dbt/profiles.yml`, `oauth`, target `dev` on `silver_dev`, `us-central1`), connection checked with `dbt debug`. Source `bronze.databento_ohlcv_1m`, model `bars_1m` (view, one row per bar, without `rtype` and `publisher_id`, plus `is_roll`, true on the first bar of a new contract: one roll, Dec 16 at 00:00 UTC), created in `silver_dev` only. 11 dbt tests on `bars_1m`: `ts_event` unique, no column null. Model `sessions` (one row per session: morning high, low, open and `morning_range_pct`, the target, and `previous_morning_range_pct`, the first feature, `NULL` on the first session), created as a table in `gold_dev` (28 rows), 6 dbt tests: `session_date` unique, no null except in `previous_morning_range_pct` (not tested). One folder per layer (`models/silver`, `models/gold`), `+schema: gold` and `+materialized: table` on the gold folder, macro `generate_schema_name` builds `<layer>_<target name>`, so `sessions` goes to `gold_dev` (checked with `dbt ls`) |
| GCP | Project `nasdaq-premarket-pipeline`, billing linked, default in gcloud on both machines |
| Decisions | ADR 0001 (Databento), 0002 (session date and calendar), 0003 (code quality tooling), 0004 (GCP region), 0005 (Terraform state), 0006 (landing format and layout), 0007 (bronze table design) |
| Machines | Linux laptop and Windows PC with WSL, both set up from the README |

In the cloud: 28 sessions (Nov 17 to Dec 24, 2026) in `landing` and in `bronze.databento_ohlcv_1m`, 37,949 rows. Not there yet: full history since 2010.

## Decided

| Decision | Reference |
| --- | --- |
| Main data source: Databento, continuous contract `NQ.v.0`, 1-minute bars | ADR 0001 |
| yfinance only for the overnight minutes Databento does not have yet (~8 h delay) | ADR 0001 |
| `session_date` = date of (New York time + 6h), session 18:00 to 17:00 New York | ADR 0002 |
| Trading calendar: `CME Globex Equity` (`pandas_market_calendars`) | ADR 0002 |
| ruff, pre-commit, GitHub Actions; pytest and mypy with the first module | ADR 0003 |
| Notebook outputs: kept locally, stripped from commits, checked by CI | ADR 0003 |
| Target: morning range % = (max high - min low) / open of the 9:30 bar, bars from 9:30 to 11:59 New York (150 bars). Was 11:29 in notebook 01, moved to noon on Dec 29: same result on 19 of 28 sessions, simpler definition | Notebook 01, checked on bronze data |
| Unique keys: `bars_1m` (ts, instrument), `bars_1d` (date, instrument) | Notebook 02 |
| GCP region: `us-central1` for the bucket and all BigQuery datasets | ADR 0004 |
| Terraform state: `gcs` backend, dedicated versioned bucket created by hand | ADR 0005 |
| Landing: Parquet, path `<source>/<schema>/<instrument>/<session_date>.parquet` | ADR 0006 |
| Bronze: one table per source and schema (`databento_ohlcv_1m`), Terraform schema, all columns kept plus `session_date`, partitioned by `session_date` | ADR 0007 |
| Landing accepts a session only with at least 99 % of the bars expected by the calendar (landing files cannot be replaced). To measure again on the older history | `sessions.py` |
| Focus on NQ only, no ETF, no single stocks, independent of any trading platform | Project scope |

## Constraints

The stack the project is built on:

- **GCP**: BigQuery as warehouse, GCS as landing zone
- **dbt** for transformations
- **Airflow** for orchestration
- **Terraform** for all cloud resources
- **Docker** for local services
- **uv** for Python, Git and GitHub with Conventional Commits

## To decide

| Decision | When | Candidates (leads only) |
| --- | --- | --- |
| ^NDX and ^VXN source | Phase 2 | yfinance, FRED |
| Data contracts | v0.3 | pydantic, pandera, none |
| Degraded Databento days | v0.3 | quality flag per day |
| Airflow setup | v0.4 | official Docker Compose, Astro CLI |
| Production hosting | v0.5 | Oracle Cloud free VM + k3s, a small cloud VM, local only |
| Model and experiment tracking | Phase 2 | MLflow; models: gradient boosting, GARCH / HAR |
| RAG stack: vector store, embeddings, LLM, chunking, evaluation | Phase 3 | To study at the start of phase 3 |
| Brief delivery | Phase 4 | Telegram, e-mail, Discord |
| Logging and alerting | v0.4 | structlog, Airflow callbacks |

## Build order

| Version | Content | Status |
| --- | --- | --- |
| v0.1 | Repo, code quality and CI, Terraform for GCS and BigQuery, first ADRs | Done |
| v0.2 | First Python module: Databento extraction, `session_date`, tests (pytest, mypy), landing in GCS, idempotent bronze load | Done |
| v0.3 | dbt silver and gold, dbt tests and docs | In progress |
| v0.4 | Airflow locally: daily DAG, retries, backfill | |
| v0.5 | Production deployment and alerts | |
| v0.6 | Phase 2: model | |
| v0.7 | Phase 3: RAG | |
| v1.0 | Phase 4: daily brief in production | |

## Phase 0: explore and decide

- [x] Public GitHub repo, `.gitignore` and `.env.example` before the first commit
- [x] Postgres 18 with Docker Compose and a named volume
- [x] Main source chosen and tested: Databento (ADR 0001)
- [x] Explore NQ, ^NDX, ^VXN: sessions, volume, target, rolls, long format, keys
- [x] Trading calendar and `session_date` validated on data (ADR 0002)
- [x] Code quality and CI (ADR 0003)
- [x] Terraform written: bucket and BigQuery datasets
- [x] Second machine set up from the README
- [x] GCP project created, billing linked, set as default
- [x] Region decided: `us-central1` (ADR 0004)
- [x] `terraform plan` then `terraform apply`: 2 APIs, bucket, 6 datasets
- [x] Budget alert: 2 € per month, alerts at 50 %, 90 %, 100 % and 100 % forecasted (Terraform)
- [x] Service account `loader` created with Terraform (IAM API, `depends_on`), no roles yet
- [x] Roles for the service account, least privilege, `_member` bindings: `storage.objectCreator` and `storage.objectViewer` on `landing`, `bigquery.jobUser` on the project, `bigquery.dataEditor` on `bronze`
- [x] README cloud setup: bootstrap (project, billing, Cloud Resource Manager API by hand), ADC with `--no-launch-browser` on WSL, `terraform.tfvars`, local state warning
- [x] Terraform state moved to a GCS bucket (ADR 0005)
- [x] Test the remote state from the Linux laptop: `terraform init` then `plan` shows no changes

## Phase 1: the pipeline

**Need:** every day, the previous session lands in BigQuery, cleaned, tested, with one row per session ready for the model. Any day can be replayed without duplicates.

**Steps known today:**

1. [x] Python package in `src/`: Databento extraction for a date or a period, long format
2. [x] `session_date` and its edge cases as the first pytest tests (Tue 16:59 NY to Nov 17, Tue 18:00 to Nov 18, Sun 18:00 to Nov 23)
3. [x] Raw files in the GCS landing bucket, never modified
4. [x] Bronze load in BigQuery, partitioned by date, reloading a day replaces its partition
5. [ ] dbt silver: types, timezone, `session_date`, roll and quality flags
6. [ ] dbt gold: one row per session (morning range, gap, realized volatility)
7. [ ] dbt tests: keys, price bounds, 1,380 bars per full session, freshness
8. [ ] Airflow DAG: extract, load, dbt build, retries, backfill
9. [ ] Production deployment and alerts (hosting to decide)

**Done when:** the DAG runs 5 days in a row alone, a one-month backfill replays without duplicates, all tests pass, the README explains the architecture.

## Phase 2: the model

**Need:** predict the morning range before 9:30 New York, and know honestly whether it beats simple references.

**Known today:**

- First step: one-off history load since 2010, in large blocks (one request per year, split by `session_date`), cost checked before paying (about $20 expected). Moved from phase 1 on Dec 28: 28 sessions are enough to build dbt
- Baselines to beat: yesterday's range, 20-session mean
- Only data known before 9:30 New York (no leakage)
- Walk-forward validation, never a random split
- Every prediction compared to the actual in the evening

**To decide at the start of the phase:** features, models, experiment tracking, how the daily prediction is served.

**Done when:** a walk-forward table compares the model to the baselines. A model that does not beat them is written down and analyzed.

## Phase 3: answers from official texts (RAG)

**Need:** every morning, answer the same questions (is there a Fed publication today? has the tone changed?) from official documents, with cited sources, without manual work.

**Known today:**

- First source: the Fed (FOMC statements, minutes, speeches): free, public, scheduled
- Second source: SEC EDGAR filings of the largest Nasdaq 100 companies: free public API
- Financial news excluded for now (licensing)
- Adding a source must mean adding one connector
- Answers must be evaluated on a fixed question set

**To decide at the start of the phase**, after a course on RAG: vector store, embedding model, LLM (API or local), chunking, evaluation method.

**Done when:** the daily answers are generated alone, cite their sources, and have a measured score.

## Phase 4: the daily brief

**Need:** receive the brief every trading day before 15:30 Paris, correct across DST changes, and track predictions over time.

**To decide:** delivery channel, format.

**Done when:** the brief arrives every trading day for 2 weeks without any manual action.

## Open questions

| Question | When | How to decide |
| --- | --- | --- |
| Do night hours (1:00 to 9:29) help the model? | Phase 2 | Walk-forward ablation, night until 9:29 vs cut at 1:00. If equal, drop yfinance night minutes |
| Does the yfinance vs Databento gap hurt predictions? | Phase 4 | Compare night features from both sources every day |
| Why is the Dec 15, 09:11 UTC bar missing? | v0.3 | Bars around it are thin (5 to 29 contracts), so a minute without trades is likely, not proven. Check the Databento quality flag for that day, and whether the session is close to the roll |
| Predict other time windows (first hour, full day)? | Phase 2 | One more column per window in the session table, each compared to its own baseline. Start with the morning only |
| Exclude degraded days? | Phase 2 | Measure the error with and without them |

## Rules

- **No tool without a need**: if there is no clear reason for it, it does not go in
- **Decide late, write it down**: a choice is made when it is needed, in an ADR
- **Leakage**: no feature uses data after 9:30 New York on the predicted day
- **Secrets**: `.env` never committed, never printed
- **Pinned versions**: tools, providers, images, never `latest`
- **Never `.loc` on an exact minute**: a bar may not exist
- **Two machines**: `git pull` when starting, `git push` when stopping
