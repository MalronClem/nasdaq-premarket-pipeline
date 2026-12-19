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

resource "google_bigquery_table" "databento_ohlcv_1m" {
  dataset_id = google_bigquery_dataset.this["bronze"].dataset_id
  table_id   = "databento_ohlcv_1m"
  schema = jsonencode([{ name = "session_date", type = "DATE", mode = "REQUIRED" },
    { name = "symbol", type = "STRING", mode = "REQUIRED" },
    { name = "volume", type = "INT64", mode = "REQUIRED" },
    { name = "instrument_id", type = "INT64", mode = "REQUIRED" },
    { name = "publisher_id", type = "INT64", mode = "REQUIRED" },
    { name = "rtype", type = "INT64", mode = "REQUIRED" },
    { name = "ts_event", type = "TIMESTAMP", mode = "REQUIRED" },
    { name = "open", type = "FLOAT64", mode = "REQUIRED" },
    { name = "high", type = "FLOAT64", mode = "REQUIRED" },
    { name = "low", type = "FLOAT64", mode = "REQUIRED" },
  { name = "close", type = "FLOAT64", mode = "REQUIRED" }])
  time_partitioning {
    type  = "DAY"
    field = "session_date"
  }
}
