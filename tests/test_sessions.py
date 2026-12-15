import datetime as dt

import pandas as pd

import market_pipeline.sessions as sessions


def test_apply_session_date():
    df = pd.DataFrame(index=pd.to_datetime(["2026-11-17 21:59:00"], utc=True))
    result = sessions.apply_session_date(df)
    assert result["session_date"].iloc[0] == dt.date(2026, 11, 17)
