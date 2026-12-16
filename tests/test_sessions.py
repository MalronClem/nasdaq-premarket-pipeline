import datetime as dt

import pandas as pd
import pytest

import market_pipeline.sessions as sessions


@pytest.mark.parametrize(
    "utc_date, expected",
    [
        (
            "2026-11-17 21:59:00",
            dt.date(2026, 11, 17),
        ),
        (
            "2026-11-17 23:00:00",
            dt.date(2026, 11, 18),
        ),
        (
            "2026-11-22 23:00:00",
            dt.date(2026, 11, 23),
        ),
    ],
)
def test_apply_session_date(utc_date, expected):
    df = pd.DataFrame(index=pd.to_datetime([utc_date], utc=True))
    result = sessions.apply_session_date(df)
    assert result["session_date"].iloc[0] == expected


def test_apply_session_date_invalid_index():
    df = pd.DataFrame(index=[1, 2, 3])  # Non-DatetimeIndex
    with pytest.raises(TypeError, match="DataFrame index must be a DatetimeIndex."):
        sessions.apply_session_date(df)
