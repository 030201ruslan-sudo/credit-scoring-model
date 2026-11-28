# Виртуальная сеть
resource "yandex_vpc_network" "main" {
  name      = "${var.project_name}-network"
  folder_id = var.folder_id
}

# Подсеть Kubernetes
resource "yandex_vpc_subnet" "main" {
  name           = "${var.project_name}-subnet"
  folder_id      = var.folder_id
  zone           = var.zone
  network_id     = yandex_vpc_network.main.id
  v4_cidr_blocks = [var.subnet_cidr]
}

# Группа безопасности Kubernetes
resource "yandex_vpc_security_group" "kubernetes" {
  name        = "${var.project_name}-k8s-sg"
  folder_id   = var.folder_id
  network_id  = yandex_vpc_network.main.id
  description = "Security group for Kubernetes"

  # Взаимодействие компонентов кластера
  ingress {
    protocol          = "ANY"
    predefined_target = "self_security_group"
    from_port         = 0
    to_port           = 65535
  }

  # Проверки состояния балансировщика
  ingress {
    protocol          = "TCP"
    predefined_target = "loadbalancer_healthchecks"
    from_port         = 0
    to_port           = 65535
  }

  # Внутренний трафик Kubernetes
  ingress {
    protocol       = "ANY"
    v4_cidr_blocks = [var.pod_cidr, var.service_cidr]
    from_port      = 0
    to_port        = 65535
  }

  # ICMP внутри подсети
  ingress {
    protocol       = "ICMP"
    v4_cidr_blocks = [var.subnet_cidr]
  }

  # Доступ администратора к Kubernetes API
  ingress {
    protocol       = "TCP"
    v4_cidr_blocks = [var.admin_cidr]
    port           = 443
  }

  ingress {
    protocol       = "TCP"
    v4_cidr_blocks = [var.admin_cidr]
    port           = 6443
  }

  # Исходящий трафик
  egress {
    protocol       = "ANY"
    v4_cidr_blocks = ["0.0.0.0/0"]
    from_port      = 0
    to_port        = 65535
  }
}
