from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "service": "pg-ch-control"}


def test_create_cluster_validation():
    # Rejects uppercase / invalid Kubernetes namespace characters
    res = client.post("/clusters", json={"cluster_id": "INVALID_ID"})
    assert res.status_code == 422


@patch("main.get_k8s_client")
def test_create_and_delete_cluster(mock_k8s):
    mock_k8s.return_value = MagicMock()

    create_res = client.post("/clusters", json={"cluster_id": "alpha"})
    assert create_res.status_code == 201
    assert create_res.json()["namespace"] == "tenant-alpha"

    del_res = client.delete("/clusters/alpha")
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "deleting"
