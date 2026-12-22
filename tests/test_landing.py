import datetime as dt
from unittest.mock import Mock

import pandas as pd
import pytest

from market_pipeline.landing import (
    build_landing_path,
    is_already_uploaded,
    read_blob_from_landing,
    upload_to_landing,
)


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


def test_upload_to_landing():
    client = Mock()
    bucket = client.bucket.return_value
    blob = bucket.blob.return_value
    bucket_name = "test-bucket"
    path = "databento/ohlcv-1m/nq/2026-12-17.parquet"
    df = pd.DataFrame({"open": [1], "close": [2]})

    upload_to_landing(client, bucket_name, path, df)

    client.bucket.assert_called_once_with(bucket_name)
    bucket.blob.assert_called_once_with(path)
    sent_bytes = blob.upload_from_string.call_args.args[0]
    assert sent_bytes.startswith(b"PAR1")


@pytest.mark.parametrize(
    "value, expected",
    [
        (
            True,
            True,
        ),
        (
            False,
            False,
        ),
    ],
)
def test_is_already_uploaded(value, expected):
    client = Mock()
    bucket = client.bucket.return_value
    blob = bucket.blob.return_value
    blob.exists.return_value = value
    bucket_name = "test-bucket"
    path = "databento/ohlcv-1m/nq/2026-12-17.parquet"

    result = is_already_uploaded(client, bucket_name, path)

    assert result is expected


def test_read_blob_from_landing():
    df = pd.DataFrame(
        {"open": [1.0, 2.0], "close": [3.0, 4.0]},
        index=pd.date_range("2026-11-16 23:00", periods=2, freq="min", tz="UTC", name="ts_event"),
    )
    client = Mock()
    bucket = client.bucket.return_value
    blob = bucket.blob.return_value
    blob.download_as_bytes.return_value = df.to_parquet()
    bucket_name = "test-bucket"
    path = "databento/ohlcv-1m/nq/2026-12-17.parquet"

    result = read_blob_from_landing(client, bucket_name, path)

    pd.testing.assert_frame_equal(result, df, check_freq=False)
