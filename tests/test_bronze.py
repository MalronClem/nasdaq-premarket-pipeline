import datetime as dt

import pytest

from market_pipeline.bronze import build_address


@pytest.mark.parametrize(
    "date, expected",
    [
        (
            dt.date(2026, 12, 17),
            "20261217",
        ),
        (
            dt.date(2026, 1, 5),
            "20260105",
        ),
    ],
)
def test_build_address(date, expected):
    dataset = "bronze"
    table = "databento_ohlcv_1m"
    address = f"bronze.databento_ohlcv_1m${expected}"

    result = build_address(dataset, table, date)

    assert result == address


def test_build_landing_path_rejects_non_date():
    with pytest.raises(TypeError, match="must be a date"):
        build_address("bronze", "databento_ohlcv_1m", "2026-12-17")


def test_build_landing_path_rejects_datetime():
    with pytest.raises(TypeError, match="not a datetime"):
        build_address("bronze", "databento_ohlcv_1m", dt.datetime(2026, 12, 17))
