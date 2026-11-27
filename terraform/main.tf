terraform {
  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 3.5.0"
    }
  }
}

# Подключаемся к локальному Kubernetes
provider "kubernetes" {
  config_path    = "~/.kube/config"
  config_context = "minikube"
}

# Создаем пространство имен
resource "kubernetes_namespace_v1" "credit_scoring" {
  metadata {
    name = "credit-scoring"
  }
}

# Ограничиваем ресурсы пространства имен
resource "kubernetes_resource_quota_v1" "credit_scoring" {
  metadata {
    name      = "credit-scoring-quota"
    namespace = kubernetes_namespace_v1.credit_scoring.metadata[0].name
  }

  spec {
    hard = {
      "requests.cpu"    = "2"
      "requests.memory" = "2Gi"
      "limits.cpu"      = "4"
      "limits.memory"   = "3Gi"
      "pods"            = "20"
    }
  }
}

# Устанавливаем стандартные ресурсы контейнеров
resource "kubernetes_limit_range_v1" "credit_scoring" {
  metadata {
    name      = "credit-scoring-limits"
    namespace = kubernetes_namespace_v1.credit_scoring.metadata[0].name
  }

  spec {
    limit {
      type = "Container"

      default_request = {
        cpu    = "100m"
        memory = "128Mi"
      }

      default = {
        cpu    = "500m"
        memory = "512Mi"
      }
    }
  }
}

# Учетная запись приложения
resource "kubernetes_service_account_v1" "credit_scoring" {
  metadata {
    name      = "credit-scoring-api"
    namespace = kubernetes_namespace_v1.credit_scoring.metadata[0].name
  }

  automount_service_account_token = false
}