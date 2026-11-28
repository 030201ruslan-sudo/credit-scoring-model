# Сетевая инфраструктура
output "network_id" {
  description = "Идентификатор виртуальной сети"
  value       = module.vpc.network_id
}

output "subnet_id" {
  description = "Идентификатор подсети"
  value       = module.vpc.subnet_id
}

output "security_group_id" {
  description = "Идентификатор группы безопасности"
  value       = module.vpc.security_group_id
}

# Kubernetes
output "cluster_id" {
  description = "Идентификатор кластера Kubernetes"
  value       = module.kubernetes.cluster_id
}

output "cluster_name" {
  description = "Название кластера Kubernetes"
  value       = module.kubernetes.cluster_name
}

output "cpu_node_group_id" {
  description = "Идентификатор группы CPU-узлов"
  value       = module.kubernetes.cpu_node_group_id
}

output "gpu_node_group_id" {
  description = "Идентификатор группы GPU-узлов"
  value       = module.kubernetes.gpu_node_group_id
}

# Объектное хранилище
output "artifacts_bucket_name" {
  description = "Название бакета ML-артефактов"
  value       = module.storage.bucket_name
}

# Мониторинг
output "monitoring_dashboard_id" {
  description = "Идентификатор дашборда мониторинга"
  value       = module.monitoring.dashboard_id
}
