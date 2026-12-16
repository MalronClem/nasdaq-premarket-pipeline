import datetime as dt

import databento as db
import pandas as pd

from market_pipeline.sessions import get_session_bounds

DATASET = "GLBX.MDP3"
SCHEMA = "ohlcv-1m"
STYPE_IN = "continuous"
SYMBOLS = ["NQ.v.0"]


def get_session_cost(client: db.Historical, session_date: dt.date) -> float:
    start, end = get_session_bounds(session_date)
    cost = client.metadata.get_cost(
        dataset=DATASET,
        schema=SCHEMA,
        stype_in=STYPE_IN,
        symbols=SYMBOLS,
        start=start,
        end=end,
    )
    return cost


def get_session_candles(client: db.Historical, session_date: dt.date) -> pd.DataFrame:
    start, end = get_session_bounds(session_date)
    candles = client.timeseries.get_range(
        dataset=DATASET,
        schema=SCHEMA,
        stype_in=STYPE_IN,
        symbols=SYMBOLS,
        start=start,
        end=end,
    )
    return candles.to_df()
