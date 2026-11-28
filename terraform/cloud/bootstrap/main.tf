terraform {
  required_version = ">= 1.10.0"

  required_providers {
    yandex = {
      source  = "yandex-cloud/yandex"
      version = "0.250.0"
    }
  }
}

provider "yandex" {
  cloud_id  = var.cloud_id
  folder_id = var.folder_id
}

# Хранилище Terraform State
resource "yandex_storage_bucket" "terraform_state" {
  bucket    = var.state_bucket_name
  folder_id = var.folder_id

  default_storage_class = "STANDARD"
  force_destroy         = false

  anonymous_access_flags {
    read        = false
    list        = false
    config_read = false
  }

  versioning {
    enabled = true
  }

  lifecycle {
    prevent_destroy = true
  }
}

output "state_bucket_name" {
  value = yandex_storage_bucket.terraform_state.bucket
}
