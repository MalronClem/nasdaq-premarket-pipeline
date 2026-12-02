# ADR 0002: Session date and trading calendar

Status: Accepted · Date: 2026-12-02

## Context

- A Globex session runs 18:00 to 17:00 New York, so one UTC day overlaps two sessions
- Weekends, holidays and short sessions (e.g. Thanksgiving) change the expected bars per session

## Decision

- `session_date` = date of (New York time + 6h)
- Trading calendar: `CME Globex Equity` from `pandas_market_calendars`

## Alternatives rejected

- **`CME_Equity` calendar**: says Nov 27 closed at 13:00, Databento data shows 13:15
- **UTC date**: splits each session in two (23:00 to 23:59 UTC on one day, the rest on the next)
- **New York date without shift**: bars from 18:00 to 23:59 New York go to the previous day

## Consequences

- Extraction: download wider than needed, then filter on `session_date` (UTC bounds cut sessions)
- Data test: each full session must have 1,380 bars, short sessions follow the calendar
- Validated on Nov 17 to 27, 2026 (`notebooks/03_calendar.ipynb`)
