import datetime as dt


def build_address(dataset: str, table: str, session_date: dt.date) -> str:
    if not isinstance(session_date, dt.date):
        raise TypeError("session_date must be a date")
    if isinstance(session_date, dt.datetime):
        raise TypeError("session_date must be a date, not a datetime")

    return f"{dataset}.{table}${session_date.strftime('%Y%m%d')}"
