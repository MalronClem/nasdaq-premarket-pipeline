# Nasdaq premarket pipeline

[![CI](https://github.com/MalronClem/nasdaq-premarket-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/MalronClem/nasdaq-premarket-pipeline/actions/workflows/ci.yml)

Daily pipeline that collects Nasdaq 100 market data and produces a pre-market brief before the US open.

Status: work in progress. Cloud infrastructure is in place (GCS, BigQuery, IAM, budget alert, all with Terraform), and the Python package can request one trading session from Databento, with tests and type checks in CI. Next: landing the raw files in GCS, then loading them into BigQuery.

## Setup

```bash
uv sync
uv run pre-commit install
uv run nbstripout --install
```

## Cloud setup (GCP and Terraform)

Every cloud resource is managed by Terraform in `infra/terraform/`, except a few bootstrap steps that must exist before the first `terraform apply`.

Requirements: [Google Cloud CLI](https://cloud.google.com/sdk/docs/install) (`gcloud`) and [Terraform](https://developer.hashicorp.com/terraform/install) 1.17 or later.

### 1. One-time GCP bootstrap

Run once per project.

```bash
# Log in the gcloud CLI as yourself
gcloud auth login

# Create the project (the ID must be unique across all of GCP)
gcloud projects create <PROJECT_ID>

# Link it to a billing account: needed to create the bucket and the datasets
gcloud billing accounts list
gcloud billing projects link <PROJECT_ID> --billing-account=<BILLING_ACCOUNT_ID>

# Make it the default project for gcloud
gcloud config set project <PROJECT_ID>

# Enable Cloud Resource Manager by hand: Terraform needs it to enable the other APIs
gcloud services enable cloudresourcemanager.googleapis.com

# Create the bucket for the Terraform state, outside Terraform so a destroy cannot delete it (ADR 0005)
gcloud storage buckets create gs://<PROJECT_ID>-tfstate \
  --location=us-central1 \
  --uniform-bucket-level-access \
  --public-access-prevention
gcloud storage buckets update gs://<PROJECT_ID>-tfstate --versioning
```

If you use your own project, also change the bucket name in the `backend "gcs"` block of `infra/terraform/versions.tf`: a backend block cannot read variables.

### 2. Credentials for Terraform

Run once per machine. Terraform does not use the `gcloud auth login` session: it reads Application Default Credentials (ADC).

```bash
gcloud auth application-default login
```

On WSL, add `--no-launch-browser`: WSL cannot open the Windows browser, so gcloud prints a link to open by hand and asks for the code it gives back.

### 3. Variables

`terraform.tfvars` is git-ignored. Copy the template, then fill in your values:

```bash
cp infra/terraform/terraform.tfvars.example infra/terraform/terraform.tfvars
```

`region` defaults to `us-central1` (ADR 0004).

### 4. Apply

```bash
cd infra/terraform
terraform init
terraform plan    # read it before applying, check "0 to destroy"
terraform apply
```

This enables the APIs, then creates the landing bucket, the BigQuery datasets, the monthly budget alert and the `loader` service account with its least privilege roles.

The Terraform state is stored in the `<PROJECT_ID>-tfstate` bucket, not on disk: Terraform can run from any machine set up with steps 2 and 3, and the bucket keeps the previous versions of the state.
