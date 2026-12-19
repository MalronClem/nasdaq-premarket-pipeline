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

MAX_SESSION_COST = 0.01
NB_CANDLES_PER_SESSION = 1380
SESSION_DATE = dt.date(2026, 11, 17)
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


def main():
    db_client = creating_db_client()
    gcs_client = creating_gcs_client()
    landing_path = build_landing_path(SOURCE, SCHEMA, INSTRUMENT, SESSION_DATE)

    if is_already_uploaded(gcs_client, BUCKET_NAME, landing_path) is False:
        session_cost = get_session_cost(db_client, SESSION_DATE)
        print(f"Session {SESSION_DATE}: cost ${session_cost:.4f}")
        if session_cost < MAX_SESSION_COST:
            session_df = get_session_candles(db_client, SESSION_DATE)
            print(f"Candles extracted: {len(session_df)}/{NB_CANDLES_PER_SESSION}")
            upload_to_landing(gcs_client, BUCKET_NAME, landing_path, session_df)
            print(f"Uploaded to gs://{BUCKET_NAME}/{landing_path}")
        else:
            sys.exit(f"Session cost is greater than ${MAX_SESSION_COST:.3f}, skipping extraction.")
    else:
        print(landing_path, "is already in GCS")


if __name__ == "__main__":
    main()
