import datetime as dt

import pandas as pd
import pandas_market_calendars as mcal

MIN_COMPLETENESS = 0.99


def validate_session_date(session_date: dt.date) -> None:
    if not isinstance(session_date, dt.date):
        raise TypeError("session_date must be a date")
    if isinstance(session_date, dt.datetime):
        raise TypeError("session_date must be a date, not a datetime")


def get_expected_bar_count(session_date: dt.date) -> int:
    calendar = mcal.get_calendar("CME Globex Equity")
    schedule = calendar.schedule(session_date, session_date)
    session = schedule.iloc[0]
    duration = session["market_close"] - session["market_open"]
    return int(duration / pd.Timedelta(minutes=1))


def is_complete_session(expected: int, received: int) -> bool:
    if received < expected * MIN_COMPLETENESS:
        return False
    else:
        return True


def apply_session_date(df: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(df.index, pd.DatetimeIndex):
        raise TypeError("DataFrame index must be a DatetimeIndex.")
    new_df = df.copy()
    new_df["session_date"] = df.index.tz_convert("America/New_York")
    new_df["session_date"] += pd.Timedelta(hours=6)
    new_df["session_date"] = new_df["session_date"].dt.date
    return new_df


def get_session_bounds(session_date: dt.date) -> tuple[pd.Timestamp, pd.Timestamp]:
    validate_session_date(session_date)
    midnight = pd.Timestamp(session_date, tz="America/New_York")
    start = midnight - pd.Timedelta(hours=6)
    end = midnight + pd.Timedelta(hours=17)
    return start, end


def get_session_dates(start: dt.date, end: dt.date) -> list[dt.date]:
    calendar = mcal.get_calendar("CME Globex Equity")
    schedule = calendar.schedule(start, end)
    return list(schedule.index.date)
