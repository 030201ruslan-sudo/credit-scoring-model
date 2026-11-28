# Дашборд мониторинга Kubernetes
resource "yandex_monitoring_dashboard" "main" {
  name        = "${var.project_name}-monitoring"
  title       = "Credit Scoring Infrastructure"
  description = "Kubernetes resource monitoring"
  folder_id   = var.folder_id

  widgets {
    chart {
      title          = "Node CPU"
      display_legend = true

      queries {
        target {
          text_mode = true
          query     = "{service=\"managed-kubernetes\", cluster_id=\"${var.cluster_id}\", name=\"node.cpu.core_usage_time\"}"
        }
      }
    }

    position {
      x = 0
      y = 0
      w = 12
      h = 6
    }
  }

  widgets {
    chart {
      title          = "Node Memory"
      display_legend = true

      queries {
        target {
          text_mode = true
          query     = "{service=\"managed-kubernetes\", cluster_id=\"${var.cluster_id}\", name=\"node.memory.used_bytes\"}"
        }
      }
    }

    position {
      x = 12
      y = 0
      w = 12
      h = 6
    }
  }

  widgets {
    chart {
      title          = "Container CPU"
      display_legend = true

      queries {
        target {
          text_mode = true
          query     = "{service=\"managed-kubernetes\", cluster_id=\"${var.cluster_id}\", name=\"container.cpu.core_usage_time\"}"
        }
      }
    }

    position {
      x = 0
      y = 6
      w = 12
      h = 6
    }
  }

  widgets {
    chart {
      title          = "Container Memory"
      display_legend = true

      queries {
        target {
          text_mode = true
          query     = "{service=\"managed-kubernetes\", cluster_id=\"${var.cluster_id}\", name=\"container.memory.used_bytes\"}"
        }
      }
    }

    position {
      x = 12
      y = 6
      w = 12
      h = 6
    }
  }
}
