# Группа CPU-узлов
resource "yandex_kubernetes_node_group" "cpu" {
  cluster_id = yandex_kubernetes_cluster.main.id
  name       = "${var.project_name}-cpu"

  instance_template {
    platform_id = "standard-v3"

    resources {
      cores         = 4
      memory        = 8
      core_fraction = 100
    }

    boot_disk {
      type = "network-ssd"
      size = 64
    }

    network_interface {
      subnet_ids         = [var.subnet_id]
      security_group_ids = [var.security_group_id]
      nat                = true
    }

    container_runtime {
      type = "containerd"
    }
  }

  scale_policy {
    fixed_scale {
      size = 2
    }
  }

  allocation_policy {
    location {
      zone = var.zone
    }
  }

  maintenance_policy {
    auto_upgrade = true
    auto_repair  = true
  }

  node_labels = {
    workload = "cpu"
  }
}

# Группа GPU-узлов
resource "yandex_kubernetes_node_group" "gpu" {
  count = var.enable_gpu ? 1 : 0

  cluster_id = yandex_kubernetes_cluster.main.id
  name       = "${var.project_name}-gpu"

  instance_template {
    platform_id = "gpu-standard-v3"

    resources {
      cores         = 8
      memory        = 48
      gpus          = 1
      core_fraction = 100
    }

    boot_disk {
      type = "network-ssd"
      size = 64
    }

    network_interface {
      subnet_ids         = [var.subnet_id]
      security_group_ids = [var.security_group_id]
      nat                = true
    }

    container_runtime {
      type = "containerd"
    }

    gpu_settings {
      gpu_environment = "runc_drivers_cuda"
    }
  }

  scale_policy {
    fixed_scale {
      size = 1
    }
  }

  allocation_policy {
    location {
      zone = var.zone
    }
  }

  maintenance_policy {
    auto_upgrade = true
    auto_repair  = true
  }

  node_labels = {
    workload = "gpu"
  }

  node_taints = [
    "nvidia.com/gpu=true:NoSchedule"
  ]
}
