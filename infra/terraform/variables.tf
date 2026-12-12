variable "project_id" {
  description = "The project ID to use for the Google Cloud resources"
  type        = string
}

variable "region" {
  description = "The region to use for the Google Cloud resources"
  type        = string
  default     = "us-central1"
}
