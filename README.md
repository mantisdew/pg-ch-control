# pg-ch-control

[![pg-ch-control CI](https://github.com/mantisdew/pg-ch-control/actions/workflows/ci.yml/badge.svg)](https://github.com/mantisdew/pg-ch-control/actions/workflows/ci.yml)

A lightweight **PostgreSQL-to-ClickHouse cluster orchestrator** paired with a **custom C++ PostgreSQL extension** (`pg_wal_pulse`).

`pg-ch-control` demonstrates end-to-end managed database architecture—combining **PostgreSQL internals (C++/PGXS)**, **control plane automation (FastAPI + Kubernetes API)**, and **declarative cloud-native infrastructure (Terraform, Kubernetes, GitHub Actions)**.

---

## Architecture Overview

| Layer | Directory | Tech Stack | Responsibility |
| :--- | :--- | :--- | :--- |
| **1. Data Plane Extension** | `extension/` | C++17, PGXS, PostgreSQL 16 C API, Docker | Compiled shared library (`pg_wal_pulse.so`) that reads live WAL insert LSN, byte deltas, and active lock-wait counts directly from PostgreSQL shared memory. |
| **2. Infrastructure & IaC** | `infra/` | Terraform, Kubernetes (`kind`), StatefulSets, ConfigMaps | Declaratively provisions a `pg-wal-pulse:16` StatefulSet (`wal_level = logical`), a ClickHouse server, and ClusterIP services so ClickHouse can query Postgres via its native `PostgreSQL` table engine. |
| **3. Control Plane API** | `control-plane/` | Python, FastAPI, Kubernetes Python Client, `pytest` | Exposes REST endpoints to provision isolated tenant namespaces, stream live `get_wal_health()` telemetry from running pods, and tear down clusters cleanly. |
| **4. CI/CD Pipeline** | `.github/workflows/` | GitHub Actions | Automatically compiles the C++ extension in Docker, validates and format-checks Terraform IaC, and runs `pytest` smoke tests on every push. |

---

## Repository Structure

```text
pg-ch-control/
├── extension/              # C++17 PGXS extension (pg_wal_pulse) + custom Postgres 16 Dockerfile
├── infra/                  # Terraform Kubernetes modules (Postgres StatefulSet + ClickHouse)
├── control-plane/          # FastAPI control plane API + pytest smoke tests
└── .github/workflows/      # GitHub Actions CI pipeline (C++ build, Terraform validate, pytest)

Quickstart

Prerequisites

Docker Desktop (Linux containers)
kind, kubectl, terraform
Python 3.11+

1. Build the Custom PostgreSQL C++ Extension Image

docker build -t pg-wal-pulse:16 ./extension

2. Spin Up the Local Kubernetes Cluster & Load Image

kind create cluster --name pg-ch-cluster
kind load docker-image pg-wal-pulse:16 --name pg-ch-cluster

3. Provision Postgres + ClickHouse via Terraform

cd infra
terraform init
terraform apply -auto-approve
kubectl get pods -n pg-ch

Verify pg_wal_pulse inside Kubernetes:

kubectl exec -it postgres-0 -n pg-ch -- psql -U postgres -c \
  "CREATE EXTENSION IF NOT EXISTS pg_wal_pulse; SELECT * FROM get_wal_health();"

Query PostgreSQL directly from ClickHouse:

kubectl exec -it deploy/clickhouse -n pg-ch -- clickhouse-client --password clickhouse --multiquery --query \
  "CREATE TABLE IF NOT EXISTS pg_events (id Int32, msg String) ENGINE = PostgreSQL('postgres-svc:5432', 'postgres', 'events', 'postgres', 'postgres'); SELECT * FROM pg_events;"

Teardown when finished:

terraform destroy -auto-approve

4. Run the FastAPI Control Plane

cd control-plane
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload

Open http://127.0.0.1:8000/docs to test the endpoints interactively:

GET /health — Control plane health check
POST /clusters — Provisions an isolated tenant-{id} namespace with pg-wal-pulse:16
GET /clusters/{id}/metrics — Streams live WAL and lock-wait telemetry from the tenant pod
DELETE /clusters/{id} — Deletes the tenant namespace and associated resources

Sample GET /clusters/alpha/metrics Response:

{
  "cluster_id": "alpha",
  "current_lsn": "0/15147F8",
  "wal_bytes_delta": 262144,
  "active_lock_waits": 0
}

5. Run Automated Tests

cd control-plane
pytest -v
