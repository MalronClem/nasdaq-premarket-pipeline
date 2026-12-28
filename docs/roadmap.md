# Roadmap: nasdaq-premarket-pipeline

Reflects what is true and known today. Updated in the same commit as the work it describes.

Last update: 2026-12-28

## How to read this file

- **Decided**: written in an ADR, backed by a test or by data
- **Constraint**: imposed by the goal of the project (learn and show these tools)
- **To decide**: chosen at the start of the phase that needs it, after learning the topic, then written in an ADR. Candidates listed here are only leads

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
| Code quality | ruff rules in `pyproject.toml`, pre-commit hooks, GitHub Actions CI (pre-commit, `nbstripout --verify`, mypy, pytest), green badge |
| Infrastructure as code | `infra/terraform/`: versions, variables, google provider, 6 APIs (Storage, BigQuery, Billing Budgets, Cloud Resource Manager, IAM, IAM Credentials), landing bucket, 6 BigQuery datasets, table `bronze.databento_ohlcv_1m` (explicit schema, all columns `REQUIRED`, partitioned by day on `session_date`), 2 € monthly budget alert, service account `loader` with 4 least privilege roles (create and read in the landing bucket, BigQuery jobs on the project, data editor on `bronze`), my user allowed to impersonate `loader` (`serviceAccountTokenCreator` on the service account, e-mail in `terraform.tfvars`). State in the GCS bucket `nasdaq-premarket-pipeline-tfstate` (versioned, created by hand), shared by both machines |
| Python package | `src/market_pipeline/`: `sessions.py` (`apply_session_date`, adds the `session_date` column, rejects an index that is not a `DatetimeIndex`; `get_session_bounds`, start and end of a session; `get_session_dates`, list of sessions between two dates, both included, from the `CME Globex Equity` calendar), `extraction.py` (`get_session_cost` and `get_session_candles` for one session, client received as a parameter, run on the real API: one session costs about $0.005), `landing.py` (`build_landing_path`, path from ADR 0006, refuses a `datetime` and any non date; `upload_to_landing`, DataFrame to Parquet bytes in memory then `upload_from_string`, client received as a parameter; `is_already_uploaded`, `blob.exists()` on the landing path; `read_blob_from_landing`, downloads the bytes and rebuilds the DataFrame with `io.BytesIO`, index `ts_event` and UTC time zone kept), `bronze.py` (`build_address`, partition id `dataset.table$YYYYMMDD` with `strftime`, refuses a `datetime` and any non date; `load_to_bronze`, `load_table_from_dataframe` on the partition with `WRITE_TRUNCATE` and the schema read from the table with `get_table`, waits with `job.result()`, no `try/except`, client received as a parameter), types checked by mypy with `pandas-stubs`, built with `uv_build`, installed in editable mode by `uv sync` |
| Scripts | `scripts/upload_to_landing_session.py`: one function per client (Databento key from `.env`, GCS as `loader` through impersonation), builds the landing path before paying, skips the session with exit code 0 if the file is already in `landing` (no Databento call), stops with exit code 1 if the cost is above a maximum, for each session between `start_date` and `end_date` (command line arguments, `YYYY-MM-DD`) downloads it and uploads it to `landing`, prints cost, bar count and `gs://` path. `SCHEMA` imported from `extraction.py`. Code in `main()` behind `if __name__ == "__main__"`. `scripts/load_to_bronze_session.py`: GCS and BigQuery clients as `loader`, for each session between `start_date` and `end_date` (command line arguments, `YYYY-MM-DD`) reads `landing`, adds `session_date`, loads the bronze partition, prints row counts; a missing file raises `NotFound` |
| Tests | pytest, `tests/test_sessions.py`: 3 `session_date` cases with `parametrize` (Tue 16:59 NY to Nov 17, Tue 18:00 to Nov 18, Sun 18:00 to Nov 23), and a wrong index raises `TypeError`; `get_session_bounds` in winter and summer time, and a wrong input raises `TypeError`; `get_session_dates` skips a weekend and Christmas. `tests/test_extraction.py`: both Databento requests checked with a fake client (`Mock`), no network, no key. `tests/test_landing.py`: path for Dec 17 and Jan 5 (zero padded), a string and a `datetime` raise `TypeError`, upload checked with a fake GCS client (bucket name, path, bytes start with `PAR1`), `is_already_uploaded` with `parametrize` on a fake blob answering `True` and `False`, `read_blob_from_landing` round trip compared with `assert_frame_equal` (`check_freq=False`). `tests/test_bronze.py`: partition id for Dec 17 and Jan 5 (zero padded), a string and a `datetime` raise `TypeError`; `load_to_bronze` with a fake BigQuery client: partition id, `WRITE_TRUNCATE`, table schema passed to the job, `result()` called once. Run in CI after mypy |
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
| Target: morning range % = (max high - min low) / open of the 9:30 bar, bars from 9:30 to 11:29 New York | Notebook 01 |
| Unique keys: `bars_1m` (ts, instrument), `bars_1d` (date, instrument) | Notebook 02 |
| GCP region: `us-central1` for the bucket and all BigQuery datasets | ADR 0004 |
| Terraform state: `gcs` backend, dedicated versioned bucket created by hand | ADR 0005 |
| Landing: Parquet, path `<source>/<schema>/<instrument>/<session_date>.parquet` | ADR 0006 |
| Bronze: one table per source and schema (`databento_ohlcv_1m`), Terraform schema, all columns kept plus `session_date`, partitioned by `session_date` | ADR 0007 |
| Focus on NQ only, no ETF, no single stocks, independent of any trading platform | Project scope |

## Constraints

Chosen because the project exists to learn and show them:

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
| v0.5 | Production deployment and alerts: **the project goes on the CV** | |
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

## Daily log

| Day | Date | Content | Status |
| --- | --- | --- | --- |
| 1 | Nov 25 | Docker Compose: Postgres 18, named volume, `.env` | Done |
| 2 | Nov 25 | Git and GitHub: `.gitignore`, `.env.example`, first push, SSH | Done |
| 3 | Nov 26 | Data sources: Databento account, availability test, ADR 0001 | Done |
| 4 | Nov 27 to Dec 1 | Exploration notebooks 01 and 02 | Done |
| 5 | Dec 2 | Trading calendar and `session_date` (notebook 03) | Done |
| 6 | Dec 2 | Code quality: ruff, pre-commit, CI, badge | Done |
| 7 | Dec 2 | ADRs 0002 and 0003 | Done |
| 8 | Dec 3 to Dec 12 | GCP: gcloud, billing, project quota (blocked until Dec 11), project `nasdaq-premarket-pipeline` created and linked to billing | Done |
| 9 | Dec 3 to Dec 12 | Terraform: versions, variables, provider, APIs, bucket, datasets; ADC, `init`, `plan`, `apply` | Done |
| - | Dec 12 | Second machine (WSL): tools, SSH key, repo, `.env`, Setup; this roadmap | Done |
| 10 | Dec 12 | GCP region: `us-central1`, storage estimate including RAG (ADR 0004) | Done |
| 11 | Dec 12 | Budget alert in Terraform: Billing Budgets API, quota project (`user_project_override`), `data` block, nested blocks | Done |
| 12 | Dec 14 | Service account: why a robot identity, identity vs permissions, IAM API, `depends_on`, `terraform fmt`, `member` format, rename (`account_id` forces replacement); IAM roles: who, what, where, least privilege, `_member` vs `_binding` vs `_policy`, `for_each` key reference | Done |
| 13 | Dec 14 | README cloud setup: bootstrap steps Terraform cannot do, reproducible from a clean machine | Done |
| 14 | Dec 14 | Terraform remote state: what the state is, `gcs` backend, state bucket by hand, `init -migrate-state` (ADR 0005) | Done |
| 15 | Dec 15 | Python package: how `import` finds code, `src/` layout, `[build-system]`, editable install | Done |
| 16 | Dec 15 | First function: `apply_session_date` moved from notebook 03 to the package, edge cases checked by hand (no pytest yet) | Done |
| 17 | Dec 15 | First pytest test: arrange, act, assert, naive vs aware dates, hard-coded expected value, seeing the test fail. | Done |
| 18 | Dec 16 | `parametrize`: one test, 3 cases on both sides of the session boundary, New York to UTC, checked that 2 cases fail without the 6h shift; ruff fixes on save in VS Code | Done |
| 19 | Dec 16 | pytest in CI: empty machine on each push, exit codes, why `uv sync` makes the package importable. First run to check on GitHub after the push | Done |
| 20 | Dec 16 | mypy: type annotations, static check vs execution, stubs, narrowing with `isinstance`, `TypeError` on a wrong index. mypy in CI | Done |
| 21 | Dec 16 | Testing an error: `pytest.raises` with `match`, how to build a DataFrame (columns, index) | Done |
| 22 | Dec 16 | `get_session_bounds`: previous day 18:00 to 17:00 New York, bounds vs last bar, time zone vs fixed offset, summer and winter cases; ingestion and brief are separate tasks | Done |
| 23 | Dec 16 | Databento extraction: cost check before download, shared constants, tuple vs string, code run at import, dependency injection (client as a parameter, the key stays out of the functions) | Done |
| 24 | Dec 16 | Fake client with `Mock`: `return_value`, chained calls, `call_args.kwargs` to check the request. Next: script that reads the key and runs the extraction for one session | Done |
| - | Dec 17 | Remote state checked from the Linux laptop: missing `terraform.tfvars` (git-ignored) caught, then `plan` shows no changes | Done |
| 25 | Dec 17 | Extraction script: `scripts/` vs `src/` (code run vs code imported), thin entry point, importing runs the file, `__name__` and `main()`, cost check that decides, first real download (Nov 17 session, $0.005): 1,380 bars, 18:00 to 16:59 New York. Errors: catch only to react, let them rise in the package, exit codes (`print` in `except` gives a false 0), cost guard stops with `sys.exit(message)` | Done |
| 26 | Dec 17 | Landing format and layout: CSV loses types, time zone and index, Parquet keeps them; GCS has no folders, only prefixes; path order follows how data is loaded (ADR 0006) | Done |
| 27 | Dec 17 | Impersonation: test locally with the exact rights of `loader`, ADC finds the identity outside the code, role on the service account itself (not the project), IAM Credentials API, `"user:${var...}"`, variables are not resources. Next: ADC as `loader` for scripts without breaking Terraform (which also reads ADC), then upload to `landing` | Done |
| 28 | Dec 18 | Impersonation in code: the ADC file (one pocket read by Terraform and Python, `refresh_token` instead of a password), why not change the global ADC, source vs target identity, scopes vs roles, `google-cloud-storage` added. Checked: `loader` lists `landing` (empty) and gets a 403 on `tfstate`, the error names `loader`. Next: move the credentials to the script and upload the Parquet to `landing` | Done |
| 29 | Dec 18 | Landing path: pure function vs network action, `str()` and `isoformat()` add the time on a `datetime`, `datetime` is a subclass of `date` (mypy and `isinstance(x, dt.date)` accept it), a silent wrong path is worse than a crash, fix the code not the test, `parametrize` names in one string, ruff magic trailing comma, E501 has no auto fix. Upload function: client injected (impersonation stays in the script), `client` to `bucket` to `blob`, `to_parquet()` without a path returns bytes, `PAR1` file signature, mypy override for `google.cloud.*` (no types published), ruff cannot format invalid syntax (`...` as a placeholder body), fake client test. Next: script that impersonates `loader`, extracts one session and uploads it | Done |
| 30 | Dec 19 | Extract and land script: the script assembles (identities and clients), the package works; credentials share one contract (`refresh`, `token`), so the client ignores how the token was made; one function per client; the extraction script was scaffolding, extract plus land is the real unit of work; fixed date for now, Airflow will pass it later; one source of truth (`SCHEMA` imported, `nq` is not `NQ.v.0`); fail fast (free path check before the paid download); return annotations are the class of the returned object; mypy sees nothing where the type is `Any` (`google.cloud`). First file in `landing` | Done |
| 31 | Dec 19 | Idempotence: a load runs again (retry, backfill), appending duplicates rows silently; landing vs bronze (files vs SQL tables); one object name per bucket, replacing an object needs delete, so `loader` gets a 403 (checked: landing stays immutable, but Databento was paid for nothing); skip if exists before paying; a GCS upload is all or nothing (file integrity, not data quality); `sys.exit(message)` is code 1, `return` is code 0. Function without parentheses is the function object (always truthy), `exists.return_value` vs `exists().return_value`, a test without `assert` always passes, `is True` stricter than `== True`. Checked: second run skips the Nov 17 session. Next: bronze load, partition by `session_date` | Done |
| 32 | Dec 19 | Bronze table: dataset is a folder, table holds rows; Terraform vs table created by the first load (explicit schema fails loudly); Parquet to BigQuery types (one `INT64`, signed); bronze keeps everything, silver chooses (`instrument_id` changes at the roll); `jsonencode` on a list of objects; `time_partitioning` on `session_date`; `_dev` datasets are for dbt targets, `bronze_dev` unused for now; bronze named after the landing prefix, `bars_1m` kept for silver; formatters refuse invalid syntax, `terraform fmt` does not split long lines. `terraform apply` creates the table (ADR 0007). Next: load one session into its partition | Done |
| 33 | Dec 22 | Bronze load, part 1: load job (free, done by BigQuery), write dispositions (`WRITE_APPEND` duplicates, `WRITE_TRUNCATE` on the whole table erases history), partition decorator `table$YYYYMMDD` replaces one day only; `load_table_from_uri` cannot add `session_date`, so `load_table_from_dataframe`; modules grouped by what they touch, not by who uses them; reading landing back: `download_as_bytes`, `read_parquet` needs a file, `io.BytesIO`; reading vs programming `return_value`; `assert` keyword vs functions that raise (`assert_frame_equal` returns `None`); Parquet drops the index `freq`. Partition id: pure function vs network action, `strftime` codes are case sensitive (`%M` minutes, `%D` US date), dots in BigQuery mean `project.dataset.table`, pass names that exist in Terraform instead of rebuilding them, a name must say what the variable holds, a test with one case did not prove the zero padding. BigQuery client matches columns and named index by name (corrected on Dec 28: with `WRITE_TRUNCATE` it does not read the table schema): `ts_event` stays the index, no `reset_index` (an unnamed index would be dropped, then the load fails on the `REQUIRED` column). `google-cloud-bigquery` added. Load function: a job is asynchronous (ticket, not result), `job.result()` waits and raises, no `try/except` in the package (Airflow retries on errors, `WRITE_TRUNCATE` makes the retry safe); annotations run at import (`dt.Date` broke test collection); bigquery ships types and storage does not, both in `google/cloud/`, so mypy needs `import google.cloud.storage as storage`; a fake client test checks only the calls the function makes (`call_args.args`, `.kwargs`, `return_value` for the job). Next: script that reads landing, applies `session_date` and loads bronze | Done |
| 34 | Dec 28 | Bronze script: landing is the restart point between a paid step and a free one; one identity, one client per service; no `if` on a missing file (a real problem must be visible). First real load refused (`REQUIRED` changed to `NULLABLE`): the library guesses types from the data but cannot guess a rule, and skips the table schema with `WRITE_TRUNCATE`; schema read from the table, so Terraform stays the only source of truth. A fake client accepts everything: only a real run shows what BigQuery refuses. Nov 17 session loaded twice: still 1,380 rows, idempotence proven on the real table | Done |
| 35 | Dec 28 | Session list: a calendar library knows market holidays, Python does not; calendar object, then `schedule` for a period (one row per session, dates in the index); `.index.date` is a numpy array, `list()` makes it comparable with `==`; tuple (fixed roles) vs list (variable length); mypy override for a library without types; a test without `assert` checks nothing; when a test fails, ask first who is wrong, the code or the expected value. Next: loop over Nov 17 to Dec 27 (28 sessions), never the current session (landing would keep an incomplete file) | Done |
| 36 | Dec 28 | Loop over a period: `process_session` handles one session, `main()` creates the clients once and loops; a crash is safe to rerun. 28 sessions loaded, 37,949 rows. Checked in SQL (`GROUP BY` with `HAVING`, `LAG` with `QUALIFY`): 3 short sessions match the calendar (Nov 26: 1,140, Nov 27 and Dec 24: 1,155), one bar missing on Dec 15 at 09:11 UTC (4:11 New York, outside the target), cause unknown. Measured: about 9 s per session for landing, 4 s for bronze, almost all network wait, so about 14 h for the full history: load it in large blocks, not with this loop | Done |
| 37 | Dec 28 | Command line arguments with `argparse`: what changes at each run is an argument, what does not is a constant; only in `scripts/`, functions in `src/` keep normal parameters; `type` receives a conversion function without parentheses (`dt.date.fromisoformat`, not `dt.date`); values read by name (`args.start_date`), not by position; arguments parsed before the clients are created, so a wrong date stops before any connection. Both scripts tested on one session | Done |

## Open questions

| Question | When | How to decide |
| --- | --- | --- |
| Do night hours (1:00 to 9:29) help the model? | Phase 2 | Walk-forward ablation, night until 9:29 vs cut at 1:00. If equal, drop yfinance night minutes |
| Does the yfinance vs Databento gap hurt predictions? | Phase 4 | Compare night features from both sources every day |
| Why is the Dec 15, 09:11 UTC bar missing? | v0.3 | Bars around it are thin (5 to 29 contracts), so a minute without trades is likely, not proven. Check the Databento quality flag for that day, and whether the session is close to the roll |
| Exclude degraded days? | Phase 2 | Measure the error with and without them |

## Schedule

- CV milestone: v0.5. The GCP quota blocked the project from Dec 3 to Dec 11: expect about 10 days of delay on the initial plan (early January)
- A few hours a day next to job applications, break at Christmas

## Rules

- **No tool without a need**: if I cannot explain why it is there, it does not go in
- **Decide late, write it down**: a choice is made when it is needed, after learning the topic, in an ADR
- **Leakage**: no feature uses data after 9:30 New York on the predicted day
- **Secrets**: `.env` never committed, never printed
- **Pinned versions**: tools, providers, images, never `latest`
- **Never `.loc` on an exact minute**: a bar may not exist
- **Two machines**: `git pull` when starting, `git push` when stopping
- **Honest CV**: only finished versions
- **Job search comes first**: one concept per day
