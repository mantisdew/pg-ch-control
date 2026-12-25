resource "kubernetes_config_map_v1" "pg_config" {
  metadata {
    name      = "postgres-config"
    namespace = kubernetes_namespace_v1.pg_ch.metadata[0].name
  }

  data = {
    "postgresql.conf" = <<-EOT
      listen_addresses = '*'
      wal_level = logical
      max_replication_slots = 4
      max_wal_senders = 4
    EOT
  }
}

resource "kubernetes_stateful_set_v1" "postgres" {
  metadata {
    name      = "postgres"
    namespace = kubernetes_namespace_v1.pg_ch.metadata[0].name
  }

  spec {
    service_name = "postgres-svc"
    replicas     = 1

    selector {
      match_labels = {
        app = "postgres"
      }
    }

    template {
      metadata {
        labels = {
          app = "postgres"
        }
      }

      spec {
        container {
          name              = "postgres"
          image             = "pg-wal-pulse:16"
          image_pull_policy = "IfNotPresent"
          args              = ["-c", "config_file=/etc/postgresql/postgresql.conf"]

          port {
            container_port = 5432
          }

          env {
            name  = "POSTGRES_PASSWORD"
            value = "postgres"
          }

          env {
            name  = "PGDATA"
            value = "/var/lib/postgresql/data/pgdata"
          }

          volume_mount {
            name       = "pg-data"
            mount_path = "/var/lib/postgresql/data"
          }

          volume_mount {
            name       = "pg-config-vol"
            mount_path = "/etc/postgresql/postgresql.conf"
            sub_path   = "postgresql.conf"
          }
        }

        volume {
          name = "pg-config-vol"
          config_map {
            name = kubernetes_config_map_v1.pg_config.metadata[0].name
          }
        }
      }
    }

    volume_claim_template {
      metadata {
        name = "pg-data"
      }
      spec {
        access_modes = ["ReadWriteOnce"]
        resources {
          requests = {
            storage = "1Gi"
          }
        }
      }
    }
  }
}

resource "kubernetes_service_v1" "postgres_svc" {
  metadata {
    name      = "postgres-svc"
    namespace = kubernetes_namespace_v1.pg_ch.metadata[0].name
  }

  spec {
    selector = {
      app = "postgres"
    }

    port {
      port        = 5432
      target_port = 5432
    }

    type = "ClusterIP"
  }
}
