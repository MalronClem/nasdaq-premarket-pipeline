import datetime as dt


def build_landing_path(source: str, schema: str, instrument: str, session_date: dt.date) -> str:
    if not isinstance(session_date, dt.date):
        raise TypeError("session_date must be a date")
    if isinstance(session_date, dt.datetime):
        raise TypeError("session_date must be a date, not a datetime")
    return f"{source}/{schema}/{instrument}/{session_date.isoformat()}.parquet"
