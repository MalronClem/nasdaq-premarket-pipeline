select
    session_date,
    symbol,
    volume,
    instrument_id,
    ts_event,
    `open`,
    high,
    low,
    `close`
from {{ source("bronze","databento_ohlcv_1m") }}
