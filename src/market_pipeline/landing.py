import datetime as dt
import io

import google.cloud.storage as storage
import pandas as pd


def build_landing_path(source: str, schema: str, instrument: str, session_date: dt.date) -> str:
    if not isinstance(session_date, dt.date):
        raise TypeError("session_date must be a date")
    if isinstance(session_date, dt.datetime):
        raise TypeError("session_date must be a date, not a datetime")
    return f"{source}/{schema}/{instrument}/{session_date.isoformat()}.parquet"


def upload_to_landing(
    client: storage.Client, bucket_name: str, path: str, df: pd.DataFrame
) -> None:
    parquet_bytes = df.to_parquet()
    bucket = client.bucket(bucket_name)
    blob = bucket.blob(path)
    blob.upload_from_string(parquet_bytes)


def is_already_uploaded(client: storage.Client, bucket_name: str, path: str) -> bool:
    bucket = client.bucket(bucket_name)
    blob = bucket.blob(path)
    return blob.exists()


def read_blob_from_landing(
    client: storage.Client, bucket_name: str, blob_name: str
) -> pd.DataFrame:
    bucket = client.bucket(bucket_name)
    blob = bucket.blob(blob_name)
    content = blob.download_as_bytes()
    buffer = io.BytesIO(content)
    df = pd.read_parquet(buffer)
    return df
