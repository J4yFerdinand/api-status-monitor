from fastapi.testclient import TestClient  # noqa: I001

from app.main import app
import app.main as main_module


client = TestClient(app)


def test_get_endpoint_history_returns_records(monkeypatch):
  endpoint = {"id": 1, "name": "GitHub API"}
  history = [
    {
      "id": 1,
      "endpoint_id": 1,
      "status": "operational",
      "latency_ms": 100,
      "checked_at": "2026-10-16T12:00:00+00:00",
    },
    {
      "id": 2,
      "endpoint_id": 1,
      "status": "slow",
      "latency_ms": 100,
      "checked_at": "2026-10-16T12:01:00+00:00",
    },
  ]

  monkeypatch.setattr(
    main_module,
    "get_endpoint",
    lambda endpoint_id: endpoint if endpoint_id == 1 else None,
  )
  monkeypatch.setattr(
    main_module,
    "list_health_checks",
    lambda endpoint_id, limit=100: history[:limit],
  )

  response = client.get("/endpoints/1/history")

  assert response.status_code == 200
  assert response.json() == history

def test_get_endpoint_history_respects_limit(monkeypatch):
  endpoint = {"id": 1, "name": "GitHub API"}
  history = [
    {"id": 1, "endpoint_id": 1, "latency_ms": 100},
    {"id": 2, "endpoint_id": 1, "latency_ms": 200},
  ]
  received = {}

  monkeypatch.setattr(
    main_module,
    "get_endpoint",
    lambda endpoint_id: endpoint,
  )

  def fake_list_health_checks(endpoint_id, limit=100):
    received["endpoint_id"] = endpoint_id
    received["limit"] = limit
    return history[:limit]
  
  monkeypatch.setattr(
    main_module,
    "list_health_checks",
    fake_list_health_checks,
  )

  response = client.get("/endpoints/1/history?limit=1")

  assert response.status_code == 200
  assert len(response.json()) == 1
  assert received == {"endpoint_id": 1, "limit": 1}

def test_get_endpoint_history_returns_404_for_missing_endpoint(
  monkeypatch
):
  monkeypatch.setattr(
    main_module,
    "get_endpoint",
    lambda endpoint_id: None,
  )

  response = client.get("/endpoints/999/history")

  assert response.status_code == 404

def test_get_endpoint_history_rejects_invalid_limit(monkeypatch):
  response = client.get("/endpoints/1/history?limit=0")

  assert response.status_code == 422
