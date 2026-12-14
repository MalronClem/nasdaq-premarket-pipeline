# ADR 0005: Terraform state in a GCS bucket

Status: Accepted · Date: 2026-12-14

## Context

- The state is local, on the WSL PC only: unusable from the second machine, lost if the disk dies
- It holds values in clear text and the repo is public: never in Git
- It needs history and a lock

## Decision

- `gcs` backend, dedicated bucket `<project_id>-tfstate` in `us-central1`, private, versioning on
- Created by hand with `gcloud`, so a `terraform destroy` cannot delete it
- Not in `landing`: the `loader` service account must not read the state

## Alternatives rejected

- **Local**: one machine, no history
- **HCP Terraform**: a new account and service for nothing GCS does not do
- **Bucket created by Terraform**: Terraform could delete its own state

## Consequences

- One more bootstrap step in the README
- The bucket name is written in the `backend` block (no variables allowed there)
