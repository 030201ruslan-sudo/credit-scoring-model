output "cluster_id" {
  value = yandex_kubernetes_cluster.main.id
}

output "cluster_name" {
  value = yandex_kubernetes_cluster.main.name
}

output "cluster_service_account_id" {
  value = yandex_iam_service_account.cluster.id
}

output "node_service_account_id" {
  value = yandex_iam_service_account.nodes.id
}

output "cpu_node_group_id" {
  value = yandex_kubernetes_node_group.cpu.id
}

output "gpu_node_group_id" {
  value = var.enable_gpu ? yandex_kubernetes_node_group.gpu[0].id : null
}
