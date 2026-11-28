variable "cloud_id" {
  type = string
}

variable "folder_id" {
  type = string
}

variable "state_bucket_name" {
  description = "Уникальное имя бакета Terraform State"
  type        = string
}
