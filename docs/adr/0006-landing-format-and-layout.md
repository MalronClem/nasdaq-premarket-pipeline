# ADR 0006: Landing file format and layout

Status: Accepted · Date: 2026-12-17

## Context

- The `landing` bucket gets one raw file per session and per source, never modified
- More sources (yfinance), schemas and instruments will come: about 4,000 files per series since 2010
- A CSV round trip loses types, the time zone and the index (tested on the Nov 17 session)

## Decision

- Format: Parquet, written with its index (`ts_event` in UTC)
- Path: `<source>/<schema>/<instrument>/<session_date>.parquet`, for example `databento/ohlcv-1m/nq/2026-11-17.parquet`
- Schema named as Databento names it (`ohlcv-1m`), instrument in lower case (`nq`, not `NQ.v.0`)
- Date as `YYYY-MM-DD`: a prefix selects a month or a year

## Alternatives rejected

- **CSV**: types guessed on reading, index and time zone lost
- **Nested folders year/month/day**: GCS has no folders, a date prefix does the same with a shorter path
- **Instrument before schema**: one table (`bars_1m`) would need one prefix per instrument

## Consequences

- One prefix loads a whole table: `databento/ohlcv-1m/`
- Files cannot be read in a text editor, only with pandas or BigQuery
