terraform {
  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.33"
    }
  }
}

provider "kubernetes" {
  config_path    = "~/.kube/config"
  config_context = "kind-pg-ch-cluster"
}

resource "kubernetes_namespace_v1" "pg_ch" {
  metadata {
    name = "pg-ch"
  }
}
