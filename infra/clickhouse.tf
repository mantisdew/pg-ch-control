resource "kubernetes_deployment_v1" "clickhouse" {
  metadata {
    name      = "clickhouse"
    namespace = kubernetes_namespace_v1.pg_ch.metadata[0].name
  }

  spec {
    replicas = 1

    selector {
      match_labels = {
        app = "clickhouse"
      }
    }

    template {
      metadata {
        labels = {
          app = "clickhouse"
        }
      }

      spec {
        container {
          name  = "clickhouse"
          image = "clickhouse/clickhouse-server:latest"

          port {
            container_port = 8123
          }
          port {
            container_port = 9000
          }

          env {
            name  = "CLICKHOUSE_USER"
            value = "default"
          }
          env {
            name  = "CLICKHOUSE_PASSWORD"
            value = "clickhouse"
          }
        }
      }
    }
  }
}

resource "kubernetes_service_v1" "clickhouse_svc" {
  metadata {
    name      = "clickhouse-svc"
    namespace = kubernetes_namespace_v1.pg_ch.metadata[0].name
  }

  spec {
    selector = {
      app = "clickhouse"
    }

    port {
      name        = "http"
      port        = 8123
      target_port = 8123
    }

    port {
      name        = "native"
      port        = 9000
      target_port = 9000
    }

    type = "ClusterIP"
  }
}
