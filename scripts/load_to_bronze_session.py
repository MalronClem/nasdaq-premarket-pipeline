import argparse
import datetime as dt

import google.auth
from google.auth import impersonated_credentials
from google.cloud import bigquery, storage

from market_pipeline.bronze import load_to_bronze
from market_pipeline.extraction import SCHEMA
from market_pipeline.landing import build_landing_path, read_blob_from_landing
from market_pipeline.sessions import apply_session_date, get_session_dates

START_DATE, END_DATE = dt.date(2026, 11, 17), dt.date(2026, 12, 27)
INSTRUMENT = "nq"
SOURCE = "databento"
BUCKET_NAME = "nasdaq-premarket-pipeline-landing"
DATASET = "bronze"
TABLE_NAME = "databento_ohlcv_1m"


def get_loader_credential():
    credentials, project = google.auth.default()
    loader_credentials = impersonated_credentials.Credentials(
        source_credentials=credentials,
        target_principal="loader@nasdaq-premarket-pipeline.iam.gserviceaccount.com",
        target_scopes=["https://www.googleapis.com/auth/cloud-platform"],
    )
    return loader_credentials, project


def creating_gcs_client() -> storage.Client:
    loader_credentials, project = get_loader_credential()
    return storage.Client(credentials=loader_credentials, project=project)


def creating_bigquery_client() -> bigquery.Client:
    loader_credentials, project = get_loader_credential()
    return bigquery.Client(credentials=loader_credentials, project=project)


def process_session(gcs_client, bq_client, session_date):
    blob_name = build_landing_path(SOURCE, SCHEMA, INSTRUMENT, session_date)
    df = read_blob_from_landing(gcs_client, BUCKET_NAME, blob_name)
    print(f"Read {len(df)} rows from gs://{BUCKET_NAME}/{blob_name}")
    df = apply_session_date(df)
    load_to_bronze(bq_client, DATASET, TABLE_NAME, session_date, df)
    print(f"Loaded {len(df)} rows into {DATASET}.{TABLE_NAME}, partition {session_date}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("start_date", type=dt.date.fromisoformat)
    parser.add_argument("end_date", type=dt.date.fromisoformat)
    args = parser.parse_args()
    gcs_client = creating_gcs_client()
    bq_client = creating_bigquery_client()
    dates_list = get_session_dates(args.start_date, args.end_date)

    for date in dates_list:
        process_session(gcs_client, bq_client, date)


if __name__ == "__main__":
    main()
