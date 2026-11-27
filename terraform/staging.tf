# Пространство имен Staging
resource "kubernetes_namespace_v1" "staging" {
  metadata {
    name = "credit-scoring-staging"
  }
}

# Ограничиваем ресурсы Staging
resource "kubernetes_resource_quota_v1" "staging" {
  metadata {
    name      = "credit-scoring-quota"
    namespace = kubernetes_namespace_v1.staging.metadata[0].name
  }

  spec {
    hard = {
      "requests.cpu"    = "1"
      "requests.memory" = "1Gi"
      "limits.cpu"      = "2"
      "limits.memory"   = "2Gi"
      "pods"            = "10"
    }
  }
}

# Стандартные ресурсы контейнеров
resource "kubernetes_limit_range_v1" "staging" {
  metadata {
    name      = "credit-scoring-limits"
    namespace = kubernetes_namespace_v1.staging.metadata[0].name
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
resource "kubernetes_service_account_v1" "staging" {
  metadata {
    name      = "credit-scoring-api"
    namespace = kubernetes_namespace_v1.staging.metadata[0].name
  }

  automount_service_account_token = false
}
