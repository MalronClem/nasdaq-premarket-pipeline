# ADR 0007: Bronze table design

Status: Accepted · Date: 2026-12-19

## Context

- Landing holds raw Parquet files, BigQuery tables are needed to query them in SQL
- A load runs again on retries and backfills: it must never duplicate rows
- A session spans two UTC dates (18:00 New York is 23:00 UTC the day before in winter)

## Decision

- One bronze table per source and schema, named after the landing prefix: `bronze.databento_ohlcv_1m`
- Created by Terraform with an explicit schema, every column `REQUIRED`
- All source columns kept, plus `session_date` (`DATE`) computed at load time with `apply_session_date`
- Partitioned by day on `session_date`: loading a session replaces its partition

## Alternatives rejected

- **Table created by the first load**: schema guessed from the file, changes silently
- **Partition on the UTC date of `ts_event`**: one session would sit in two partitions
- **`session_date` read from the file path only**: a bar from another session would be mislabeled silently
- **Name `bars_1m`**: kept for the unified long table in silver (notebook 02)
- **Drop unused columns**: `instrument_id` changes at each roll, needed for roll flags

## Consequences

- A change in the source format makes the load fail loudly
- A new source or schema means a new table in Terraform
- Renaming `table_id` later forces Terraform to destroy and recreate the table
