import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/test.db")
    with TestClient(app) as c:  # "with" runs startup, which creates the table
        yield c


def test_health_and_ready(client):
    assert client.get("/healthz").json() == {"status": "broken"}
    assert client.get("/readyz").status_code == 200


def test_create_and_list(client):
    created = client.post("/tasks", json={"title": "learn docker"})
    assert created.status_code == 201
    assert created.json()["title"] == "learn docker"
    tasks = client.get("/tasks").json()
    assert [t["title"] for t in tasks] == ["learn docker"]


def test_empty_title_is_rejected(client):
    assert client.post("/tasks", json={"title": ""}).status_code == 422


def test_mark_done(client):
    task_id = client.post("/tasks", json={"title": "write tests"}).json()["id"]
    response = client.patch(f"/tasks/{task_id}", json={"done": True})
    assert response.status_code == 200
    assert response.json()["done"] is True


def test_delete_and_missing(client):
    task_id = client.post("/tasks", json={"title": "temp"}).json()["id"]
    assert client.delete(f"/tasks/{task_id}").status_code == 204
    assert client.delete(f"/tasks/{task_id}").status_code == 404
    assert client.patch("/tasks/9999", json={"done": True}).status_code == 404


def test_metrics_are_exposed(client):
    client.get("/tasks")
    body = client.get("/metrics").text
    assert 'http_requests_total{method="GET",route="/tasks",status="200"}' in body
    assert "http_request_duration_seconds_bucket" in body


def test_failure_injection(client, monkeypatch):
    monkeypatch.setattr("app.main.FAILURE_RATE", 1.0)
    assert client.get("/tasks").status_code == 500
    assert client.get("/healthz").status_code == 200  # health checks are never affected
    body = client.get("/metrics").text
    assert 'http_requests_total{method="GET",route="/tasks",status="500"}' in body
