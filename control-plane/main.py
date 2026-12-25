from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from kubernetes import client, config
from kubernetes.client.rest import ApiException
from kubernetes.stream import stream

app = FastAPI(title="pg-ch-control API", version="1.0.0")


class ClusterRequest(BaseModel):
    cluster_id: str = Field(..., pattern="^[a-z0-9-]+$", min_length=3, max_length=32)


def get_k8s_client() -> client.CoreV1Api:
    """Loads local kubeconfig (pointing to kind-pg-ch-cluster)."""
    config.load_kube_config(context="kind-pg-ch-cluster")
    return client.CoreV1Api()


@app.get("/health")
def health():
    return {"status": "ok", "service": "pg-ch-control"}


@app.post("/clusters", status_code=201)
def create_cluster(req: ClusterRequest):
    v1 = get_k8s_client()
    ns_name = f"tenant-{req.cluster_id}"

    # 1. Create isolated tenant namespace
    ns_body = client.V1Namespace(metadata=client.V1ObjectMeta(name=ns_name))
    try:
        v1.create_namespace(body=ns_body)
    except ApiException as e:
        if e.status == 409:
            raise HTTPException(status_code=409, detail=f"Cluster '{req.cluster_id}' already exists.")
        raise HTTPException(status_code=500, detail=str(e))

    # 2. Deploy custom pg-wal-pulse:16 Postgres pod
    pod_body = client.V1Pod(
        metadata=client.V1ObjectMeta(name="postgres-0", labels={"app": "postgres"}),
        spec=client.V1PodSpec(
            containers=[
                client.V1Container(
                    name="postgres",
                    image="pg-wal-pulse:16",
                    image_pull_policy="IfNotPresent",
                    ports=[client.V1ContainerPort(container_port=5432)],
                    env=[client.V1EnvVar(name="POSTGRES_PASSWORD", value="postgres")],
                )
            ]
        ),
    )
    v1.create_namespaced_pod(namespace=ns_name, body=pod_body)

    # 3. Expose Postgres internally via ClusterIP Service
    svc_body = client.V1Service(
        metadata=client.V1ObjectMeta(name="postgres-svc"),
        spec=client.V1ServiceSpec(
            selector={"app": "postgres"},
            ports=[client.V1ServicePort(port=5432, target_port=5432)],
            type="ClusterIP",
        ),
    )
    v1.create_namespaced_service(namespace=ns_name, body=svc_body)

    return {"cluster_id": req.cluster_id, "namespace": ns_name, "status": "provisioning"}


@app.get("/clusters/{cluster_id}/metrics")
def get_cluster_metrics(cluster_id: str):
    v1 = get_k8s_client()
    ns_name = f"tenant-{cluster_id}"

    sql = (
        "CREATE EXTENSION IF NOT EXISTS pg_wal_pulse; "
        "SELECT current_lsn, wal_bytes_delta, active_lock_waits FROM get_wal_health();"
    )
    exec_cmd = ["psql", "-U", "postgres", "-t", "-A", "-F", ",", "-c", sql]

    try:
        output = stream(
            v1.connect_get_namespaced_pod_exec,
            "postgres-0",
            ns_name,
            command=exec_cmd,
            stderr=True,
            stdin=False,
            stdout=True,
            tty=False,
        )
    except ApiException as e:
        raise HTTPException(status_code=404, detail=f"Cluster '{cluster_id}' not ready or not found: {e.reason}")

    # Parse the last non-empty CSV line (current_lsn,wal_bytes_delta,active_lock_waits)
    lines = [line.strip() for line in output.splitlines() if "," in line]
    if not lines:
        raise HTTPException(status_code=503, detail=f"Postgres is still starting up. Raw output: {output.strip()}")

    lsn, delta, locks = lines[-1].split(",")
    return {
        "cluster_id": cluster_id,
        "current_lsn": lsn,
        "wal_bytes_delta": int(delta),
        "active_lock_waits": int(locks),
    }


@app.delete("/clusters/{cluster_id}")
def delete_cluster(cluster_id: str):
    v1 = get_k8s_client()
    ns_name = f"tenant-{cluster_id}"
    try:
        v1.delete_namespace(name=ns_name)
    except ApiException as e:
        if e.status == 404:
            raise HTTPException(status_code=404, detail=f"Cluster '{cluster_id}' not found.")
        raise HTTPException(status_code=500, detail=str(e))

    return {"cluster_id": cluster_id, "namespace": ns_name, "status": "deleting"}
