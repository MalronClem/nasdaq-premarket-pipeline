import datetime as dt

import pandas as pd
from google.cloud import bigquery

import market_pipeline.sessions as sessions


def build_address(dataset: str, table: str, session_date: dt.date) -> str:
    sessions.validate_session_date(session_date)

    return f"{dataset}.{table}${session_date.strftime('%Y%m%d')}"


def load_to_bronze(
    client: bigquery.Client,
    dataset: str,
    table: str,
    session_date: dt.date,
    df: pd.DataFrame,
) -> None:
    partition_id = build_address(dataset, table, session_date)
    schema = client.get_table(f"{dataset}.{table}").schema
    job_config = bigquery.LoadJobConfig(
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE, schema=schema
    )
    job = client.load_table_from_dataframe(
        df,
        partition_id,
        job_config=job_config,
    )
    job.result()
