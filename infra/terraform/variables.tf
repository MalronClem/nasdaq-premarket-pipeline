variable "project_id" {
  description = "The project ID to use for the Google Cloud resources"
  type        = string
}

variable "region" {
  description = "The region to use for the Google Cloud resources"
  type        = string
  default     = "us-central1"
}

variable "billing_account_id" {
  description = "The billing account ID to use for the Google Cloud resources"
  type        = string
}

variable "impersonator_loader_email" {
  description = "Email of the user allowed to impersonate the loader service account"
  type        = string
}
