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

def test_get_endpoint_uptime_returns_metrics(monkeypatch):
  uptime = {
    "endpoint_id": 1,
    "successful_checks": 3,
    "failed_checks": 1,
    "unknown_checks": 1,
    "total_checks": 5,
    "classified_checks": 4,
    "uptime_percentage": 75.0,
  }

  monkeypatch.setattr(
    main_module,
    "get_endpoint_uptime",
    lambda endpoint_id: uptime if endpoint_id == 1 else None,
  )

  response = client.get("/endpoints/1/uptime")

  assert response.status_code == 200
  assert response.json() == uptime

def test_get_endpoint_uptime_returns_zero_without_history(monkeypatch):
  uptime = {
    "endpoint_id": 1,
    "successful_checks": 0,
    "failed_checks": 0,
    "unknown_checks": 0,
    "total_checks": 0,
    "classified_checks": 0,
    "uptime_percentage": 0.0,
  }

  monkeypatch.setattr(
    main_module,
    "get_endpoint_uptime",
    lambda endpoint_id: uptime if endpoint_id == 1 else None,
  )

  response = client.get("/endpoints/1/uptime")

  assert response.status_code == 200
  assert response.json() == uptime

def test_get_endpoint_uptime_returns_404_for_missing_endpoint(
  monkeypatch,
):
  monkeypatch.setattr(
    main_module,
    "get_endpoint_uptime",
    lambda endpoint_id: None,
  )

  response = client.get("/endpoints/999/uptime")

  assert response.status_code == 404
  assert response.json() == {
    "error": {
      "code": "ENDPOINT_NOT_FOUND",
      "message": "Endpoint not found",
    },
  }

def test_get_endpoint_response_times_returns_metrics(monkeypatch):
  response_times = {
    "endpoint_id": 1,
    "average_latency_ms": 150.0,
    "min_latency_ms": 100,
    "max_latency_ms": 200,
    "count": 2,
    "series": [
      {
        "checked_at": "2026-10-16T12:00:00+00:00",
        "latency_ms": 100,
      },
      {
        "checked_at": "2026-10-16T12:01:00+00:00",
        "latency_ms": 200,
      },
    ],
  }

  monkeypatch.setattr(
    main_module,
    "get_endpoint_response_times",
    lambda endpoint_id: (
      response_times if endpoint_id == 1 else None
    ),
  )

  response = client.get("/endpoints/1/response-times")

  assert response.status_code == 200
  assert response.json() == response_times

def test_get_endpoint_response_times_returns_empty_metrics(
  monkeypatch,
):
  response_times = {
    "endpoint_id": 1,
    "average_latency_ms": None,
    "min_latency_ms": None,
    "max_latency_ms": None,
    "count": 0,
    "series": [],
  }

  monkeypatch.setattr(
    main_module,
    "get_endpoint_response_times",
    lambda endpoint_id: response_times,
  )

  response = client.get("/endpoints/1/response-times")

  assert response.status_code == 200
  assert response.json() == response_times

def test_get_endpoint_response_times_returns_404_for_missing_endpoint(
  monkeypatch,
):
  monkeypatch.setattr(
    main_module,
    "get_endpoint_response_times",
    lambda endpoint_id: None,
  )

  response = client.get("/endpoints/999/response-times")

  assert response.status_code == 404
  assert response.json() == {
    "error": {
      "code": "ENDPOINT_NOT_FOUND",
      "message": "Endpoint not found",
    },
  }

def test_health_ready_returns_200_when_database_is_available(
  monkeypatch,
):
  monkeypatch.setattr(
    main_module,
    "check_database_connection",
    lambda: True,
  )

  response = client.get("/health/ready")

  assert response.status_code == 200
  assert response.json() == {
    "status": "ok",
    "database": "ok",
  }

def test_health_ready_returns_503_when_database_is_unavailable(
  monkeypatch,
):
  monkeypatch.setattr(
    main_module,
    "check_database_connection",
    lambda: False,
  )

  response = client.get("/health/ready")

  assert response.status_code == 503
  assert response.json() == {
    "status": "error",
    "database": "unavailable",
  }

def test_health_remains_available_when_database_is_unavailable(
  monkeypatch,
):
  monkeypatch.setattr(
    main_module,
    "check_database_connection",
    lambda: False,
  )

  response = client.get("/health")

  assert response.status_code == 200
  assert response.json() == {
    "status": "ok",
  }

def test_metrics_endpoint_returns_prometheus_format(monkeypatch):
  expected_metrics = (
    "# TYPE checks_total counter\n"
    "checks_total 1\n"
  )

  monkeypatch.setattr(
    main_module,
    "render_metrics",
    lambda: expected_metrics,
  )

  response = client.get("/metrics")

  assert response.status_code == 200
  assert response.text == expected_metrics
  assert response.headers["content-type"].startswith("text/plain")
  assert "version=0.0.4" in response.headers["content-type"]
