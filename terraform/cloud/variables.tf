variable "cloud_id" {
  description = "Идентификатор облака"
  type        = string
}

variable "folder_id" {
  description = "Идентификатор каталога"
  type        = string
}

variable "zone" {
  description = "Зона доступности"
  type        = string
  default     = "ru-central1-a"
}

variable "project_name" {
  description = "Название проекта"
  type        = string
  default     = "credit-scoring"
}

variable "enable_gpu" {
  description = "Создание группы GPU-узлов"
  type        = bool
  default     = false
}

variable "admin_cidr" {
  description = "Разрешенная сеть администратора"
  type        = string
}

variable "artifacts_bucket_name" {
  description = "Уникальное имя бакета для ML-артефактов"
  type        = string
}
