select
    session_date,
    symbol,
    volume,
    instrument_id,
    ts_event,
    `open`,
    high,
    low,
    `close`,
    coalesce(instrument_id != lag(instrument_id) over (order by ts_event), false) as is_roll
from {{ source("bronze","databento_ohlcv_1m") }}
