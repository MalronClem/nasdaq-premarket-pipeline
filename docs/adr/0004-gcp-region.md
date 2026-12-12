# ADR 0004: GCP region

Status: Accepted · Date: 2026-12-12

## Context

- A bucket or a BigQuery dataset cannot change location after creation: a wrong choice means creating new ones and copying all the data
- BigQuery loads files from the landing bucket: both should be in the same region
- The pipeline is a batch job that runs once per trading day, so network latency does not matter
- The data is public market data (NQ bars, macro events), with no personal data, so data residency rules (GDPR) do not apply
- Budget: the Cloud Storage free tier (5 GB of Standard storage per month) only applies in `us-central1`, `us-east1` and `us-west1`. The BigQuery free tier (10 GB storage, 1 TB queries per month) applies in every region
- Expected data size: 1-minute NQ bars since 2010 are a few million rows, well under 1 GB

## Decision

- **Region: `us-central1`** for the landing bucket and all BigQuery datasets
- Reason: in the Cloud Storage free tier, and the data stays small enough to fit in it
- Set as the default of `var.region` in `infra/terraform/variables.tf`

## Alternatives rejected

- **EU region (`europe-west1`)**: closer to Paris, but latency does not matter for a daily batch and there is no Cloud Storage free tier there
- **Other US free tier regions (`us-east1`, `us-west1`)**: equivalent for this project, no reason to prefer them
- **Multi-region (`US`)**: more resilience than a learning project needs, costs more and is not in the free tier

## Consequences

- The location is permanent: changing it later means recreating the bucket and datasets and copying the data
- Future resources (Airflow hosting, model serving, RAG storage) should go in the same region when they run on GCP
- The free tier is limited to 5 GB: if the landing bucket grows past it, storage becomes paid, so keep raw files compact (parquet) and check the size from time to time
- Phase 3 (RAG documents, mainly SEC EDGAR filings) may go past the 5 GB free tier: expected cost about $0.02 per GB per month, to be estimated when the RAG scope is decided
