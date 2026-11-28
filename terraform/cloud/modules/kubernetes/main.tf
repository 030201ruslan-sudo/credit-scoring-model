# Сервисный аккаунт кластера
resource "yandex_iam_service_account" "cluster" {
  name      = "${var.project_name}-cluster-sa"
  folder_id = var.folder_id
}

# Сервисный аккаунт рабочих узлов
resource "yandex_iam_service_account" "nodes" {
  name      = "${var.project_name}-nodes-sa"
  folder_id = var.folder_id
}

# Права для управления кластером
resource "yandex_resourcemanager_folder_iam_member" "cluster_roles" {
  for_each = toset([
    "k8s.clusters.agent",
    "vpc.publicAdmin",
    "load-balancer.admin"
  ])

  folder_id = var.folder_id
  role      = each.value
  member    = "serviceAccount:${yandex_iam_service_account.cluster.id}"
}

# Доступ рабочих узлов к Container Registry
resource "yandex_resourcemanager_folder_iam_member" "node_registry" {
  folder_id = var.folder_id
  role      = "container-registry.images.puller"
  member    = "serviceAccount:${yandex_iam_service_account.nodes.id}"
}

# Управляемый кластер Kubernetes
resource "yandex_kubernetes_cluster" "main" {
  name      = "${var.project_name}-cluster"
  folder_id = var.folder_id

  network_id = var.network_id

  cluster_ipv4_range = var.pod_cidr
  service_ipv4_range = var.service_cidr

  master {
    zonal {
      zone      = var.zone
      subnet_id = var.subnet_id
    }

    public_ip          = true
    security_group_ids = [var.security_group_id]
  }

  service_account_id      = yandex_iam_service_account.cluster.id
  node_service_account_id = yandex_iam_service_account.nodes.id

  release_channel         = "REGULAR"
  network_policy_provider = "CALICO"

  depends_on = [
    yandex_resourcemanager_folder_iam_member.cluster_roles,
    yandex_resourcemanager_folder_iam_member.node_registry
  ]
}
