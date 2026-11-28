# Хранилище моделей и результатов экспериментов
resource "yandex_storage_bucket" "artifacts" {
  bucket    = var.bucket_name
  folder_id = var.folder_id

  default_storage_class = "STANDARD"
  max_size              = 10737418240
  force_destroy         = false

  # Запрещаем публичный доступ
  anonymous_access_flags {
    read        = false
    list        = false
    config_read = false
  }

  # Сохраняем версии файлов
  versioning {
    enabled = true
  }
}
