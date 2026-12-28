import datetime as dt

import pandas as pd
import pandas_market_calendars as mcal


def apply_session_date(df: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(df.index, pd.DatetimeIndex):
        raise TypeError("DataFrame index must be a DatetimeIndex.")
    new_df = df.copy()
    new_df["session_date"] = df.index.tz_convert("America/New_York")
    new_df["session_date"] += pd.Timedelta(hours=6)
    new_df["session_date"] = new_df["session_date"].dt.date
    return new_df


def get_session_bounds(session_date: dt.date) -> tuple[pd.Timestamp, pd.Timestamp]:
    if not isinstance(session_date, dt.date):
        raise TypeError("Input must be a datetime.date.")
    midnight = pd.Timestamp(session_date, tz="America/New_York")
    start = midnight - pd.Timedelta(hours=6)
    end = midnight + pd.Timedelta(hours=17)
    return start, end


def get_session_dates(start: dt.date, end: dt.date) -> list[dt.date]:
    calendar = mcal.get_calendar("CME Globex Equity")
    schedule = calendar.schedule(start, end)
    return list(schedule.index.date)
