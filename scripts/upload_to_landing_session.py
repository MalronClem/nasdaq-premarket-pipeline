import argparse
import datetime as dt
import os
import sys

import databento as db
import google.auth
from dotenv import load_dotenv
from google.auth import impersonated_credentials
from google.cloud import storage

from market_pipeline.extraction import SCHEMA, get_session_candles, get_session_cost
from market_pipeline.landing import build_landing_path, is_already_uploaded, upload_to_landing
from market_pipeline.sessions import get_expected_bar_count, get_session_dates, is_complete_session

MAX_SESSION_COST = 0.01
INSTRUMENT = "nq"
SOURCE = "databento"
BUCKET_NAME = "nasdaq-premarket-pipeline-landing"


def creating_db_client() -> db.Historical:
    load_dotenv()
    db_api_key = os.getenv("DATABENTO_API_KEY")
    return db.Historical(db_api_key)


def creating_gcs_client() -> storage.Client:
    credentials, project = google.auth.default()
    loader_credentials = impersonated_credentials.Credentials(
        source_credentials=credentials,
        target_principal="loader@nasdaq-premarket-pipeline.iam.gserviceaccount.com",
        target_scopes=["https://www.googleapis.com/auth/cloud-platform"],
    )
    return storage.Client(credentials=loader_credentials, project=project)


def process_session(db_client, gcs_client, session_date):
    landing_path = build_landing_path(SOURCE, SCHEMA, INSTRUMENT, session_date)

    if is_already_uploaded(gcs_client, BUCKET_NAME, landing_path) is False:
        session_cost = get_session_cost(db_client, session_date)
        print(f"Session {session_date}: cost ${session_cost:.4f}")
        if session_cost < MAX_SESSION_COST:
            session_df = get_session_candles(db_client, session_date)
            nb_candles_expected = get_expected_bar_count(session_date)
            print(f"Candles extracted: {len(session_df)}/{nb_candles_expected}")
            if is_complete_session(nb_candles_expected, len(session_df)):
                upload_to_landing(gcs_client, BUCKET_NAME, landing_path, session_df)
                print(f"Uploaded to gs://{BUCKET_NAME}/{landing_path}")
            else:
                sys.exit(
                    f"Session {session_date} is incomplete: "
                    f"{len(session_df)}/{nb_candles_expected} candles, nothing uploaded."
                )
        else:
            sys.exit(f"Session cost is greater than ${MAX_SESSION_COST:.3f}, skipping extraction.")
    else:
        print(landing_path, "is already in GCS")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("start_date", type=dt.date.fromisoformat)
    parser.add_argument("end_date", type=dt.date.fromisoformat)
    args = parser.parse_args()
    gcs_client = creating_gcs_client()
    db_client = creating_db_client()
    dates_list = get_session_dates(args.start_date, args.end_date)

    for date in dates_list:
        process_session(db_client, gcs_client, date)


if __name__ == "__main__":
    main()
