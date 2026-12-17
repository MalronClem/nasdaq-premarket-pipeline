resource "google_service_account" "loader" {
  account_id   = "loader"
  display_name = "Loader"
  description  = "Service account for the loader"
  depends_on   = [google_project_service.iam]
}

resource "google_storage_bucket_iam_member" "loader_landing_creator" {
  bucket = google_storage_bucket.landing.name
  role   = "roles/storage.objectCreator"
  member = google_service_account.loader.member
}

resource "google_storage_bucket_iam_member" "loader_landing_reader" {
  bucket = google_storage_bucket.landing.name
  role   = "roles/storage.objectViewer"
  member = google_service_account.loader.member
}

resource "google_project_iam_member" "loader_project_job_launcher" {
  project = var.project_id
  role    = "roles/bigquery.jobUser"
  member  = google_service_account.loader.member
}

resource "google_bigquery_dataset_iam_member" "loader_bronze_data_editor" {
  dataset_id = google_bigquery_dataset.this["bronze"].dataset_id
  role       = "roles/bigquery.dataEditor"
  member     = google_service_account.loader.member
}

resource "google_service_account_iam_member" "impersonator_loader_token_creator" {
  service_account_id = google_service_account.loader.name
  role               = "roles/iam.serviceAccountTokenCreator"
  member             = "user:${var.impersonator_loader_email}"
}
