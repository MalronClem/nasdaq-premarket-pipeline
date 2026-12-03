locals {
  datasets = {
    "bronze" = {
      description = "Raw data loaded as is from the landing bucket"
    }
    "silver" = {
      description = "Cleaned and typed data, one row per bar"
    }
    "gold" = {
      description = "Business tables: sessions, target and features"
    }
    "bronze_dev" = {
      description = "Dev copy of bronze"
    }
    "silver_dev" = {
      description = "Dev copy of silver"
    }
    "gold_dev" = {
      description = "Dev copy of gold"
    }
  }
}

resource "google_bigquery_dataset" "this" {
  for_each    = local.datasets
  dataset_id  = each.key
  description = each.value.description
  location    = var.region
}
