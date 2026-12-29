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


@pytest.mark.parametrize(
    "session_date, start, end",
    [
        (
            dt.date(2026, 11, 17),
            pd.Timestamp("2026-11-16 23:00:00", tz="UTC"),
            pd.Timestamp("2026-11-17 22:00:00", tz="UTC"),
        ),
        (
            dt.date(2026, 11, 18),
            pd.Timestamp("2026-11-17 23:00:00", tz="UTC"),
            pd.Timestamp("2026-11-18 22:00:00", tz="UTC"),
        ),
        (
            dt.date(2026, 11, 23),
            pd.Timestamp("2026-11-22 23:00:00", tz="UTC"),
            pd.Timestamp("2026-11-23 22:00:00", tz="UTC"),
        ),
        (
            dt.date(2026, 7, 14),
            pd.Timestamp("2026-7-13 22:00:00", tz="UTC"),
            pd.Timestamp("2026-7-14 21:00:00", tz="UTC"),
        ),
    ],
)
def test_get_session_bounds(session_date, start, end):
    actual_start, actual_end = sessions.get_session_bounds(session_date)
    assert actual_start == start
    assert actual_end == end


def test_get_session_bounds_invalid_input():
    with pytest.raises(TypeError, match="session_date must be a date"):
        sessions.get_session_bounds("2026-11-17")


def test_get_session_bounds_rejects_datetime():
    with pytest.raises(TypeError, match="not a datetime"):
        sessions.get_session_bounds(dt.datetime(2026, 11, 17, 15, 0))


@pytest.mark.parametrize(
    "start, end, expected",
    [
        (
            dt.date(2026, 11, 20),
            dt.date(2026, 11, 23),
            [dt.date(2026, 11, 20), dt.date(2026, 11, 23)],
        ),
        (
            dt.date(2026, 12, 24),
            dt.date(2026, 12, 28),
            [dt.date(2026, 12, 24), dt.date(2026, 12, 28)],
        ),
    ],
)
def test_get_session_dates(start, end, expected):

    result = sessions.get_session_dates(start, end)
    assert result == expected


@pytest.mark.parametrize(
    "session_date, expected",
    [
        (dt.date(2026, 11, 17), 1380),
        (dt.date(2026, 11, 26), 1140),
        (dt.date(2026, 11, 27), 1155),
    ],
)
def test_get_expected_bar_count(session_date, expected):
    assert sessions.get_expected_bar_count(session_date) == expected


@pytest.mark.parametrize(
    "expected, received, result",
    [
        (1380, 1380, True),
        (1380, 1379, True),
        (1380, 1320, False),
        (1380, 0, False),
    ],
)
def test_is_complete_session(expected, received, result):
    assert sessions.is_complete_session(expected=expected, received=received) is result
