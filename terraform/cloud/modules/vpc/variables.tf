variable "project_name" {
  type = string
}

variable "folder_id" {
  type = string
}

variable "zone" {
  type = string
}

variable "subnet_cidr" {
  type    = string
  default = "10.10.0.0/24"
}

variable "pod_cidr" {
  type    = string
  default = "10.112.0.0/16"
}

variable "service_cidr" {
  type    = string
  default = "10.96.0.0/16"
}

variable "admin_cidr" {
  description = "Разрешенная сеть администратора"
  type        = string
}
