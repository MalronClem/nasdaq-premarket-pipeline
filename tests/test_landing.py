import datetime as dt

import pytest

from market_pipeline.landing import build_landing_path


@pytest.mark.parametrize(
    "date, expected",
    [
        (
            dt.date(2026, 12, 17),
            "2026-12-17",
        ),
        (
            dt.date(2026, 1, 5),
            "2026-01-05",
        ),
    ],
)
def test_build_landing_path(date, expected):
    source = "databento"
    schema = "ohlcv-1m"
    instrument = "nq"
    session_date = date

    path = build_landing_path(source, schema, instrument, session_date)

    assert path == f"databento/ohlcv-1m/nq/{expected}.parquet"


def test_build_landing_path_rejects_non_date():
    with pytest.raises(TypeError, match="must be a date"):
        build_landing_path("databento", "ohlcv-1m", "nq", "2026-12-17")


def test_build_landing_path_rejects_datetime():
    with pytest.raises(TypeError, match="not a datetime"):
        build_landing_path("databento", "ohlcv-1m", "nq", dt.datetime(2026, 12, 17))
