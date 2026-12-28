import datetime as dt
from unittest.mock import Mock

import pandas as pd
import pytest
from google.cloud import bigquery

from market_pipeline.bronze import build_address, load_to_bronze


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


def test_build_address_rejects_non_date():
    with pytest.raises(TypeError, match="must be a date"):
        build_address("bronze", "databento_ohlcv_1m", "2026-12-17")


def test_build_address_rejects_datetime():
    with pytest.raises(TypeError, match="not a datetime"):
        build_address("bronze", "databento_ohlcv_1m", dt.datetime(2026, 12, 17))


def test_load_to_bronze():
    client = Mock()
    dataset = "bronze"
    table = "databento_ohlcv_1m"
    session_date = dt.date(2026, 11, 17)
    df = pd.DataFrame({"open": [1], "close": [2]})
    address = "bronze.databento_ohlcv_1m$20261117"
    write_disposition = "WRITE_TRUNCATE"
    job = client.load_table_from_dataframe.return_value
    table_schema = [
        bigquery.SchemaField("open", "FLOAT64", mode="REQUIRED"),
        bigquery.SchemaField("close", "FLOAT64", mode="REQUIRED"),
    ]
    client.get_table.return_value.schema = table_schema

    load_to_bronze(client, dataset, table, session_date, df)

    load_call = client.load_table_from_dataframe.call_args
    job_config = load_call.kwargs["job_config"]
    assert load_call.args[1] == address
    assert job_config.write_disposition == write_disposition
    assert job_config.schema == table_schema
    job.result.assert_called_once()
