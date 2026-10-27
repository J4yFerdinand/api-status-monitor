import asyncio
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

import app.database as database_module
import app.main as main_module
import app.storage as storage_module


@pytest.fixture
def integration_client(tmp_path, monkeypatch):
  database_module.DATABASE_PATH = tmp_path / "integration.db"

  async def idle_monitor():
    await asyncio.Event().wait()

  monkeypatch.setattr(main_module, "monitor", idle_monitor)

  with TestClient(main_module.app) as client:
    yield client

def test_create_and_retrieve_endpoint(integration_client):
  endpoint_data = {
    "name": "Integration Test API",
    "url": "https://example.com/api",
    "method": "GET",
  }

  create_response = integration_client.post(
    "/endpoints",
    json=endpoint_data,
  )

  assert create_response.status_code == 201

  created_endpoint = create_response.json()

  assert created_endpoint["name"] == endpoint_data["name"]
  assert created_endpoint["url"] == endpoint_data["url"]
  assert "id" in created_endpoint

  endpoint_id = created_endpoint["id"]

  get_response = integration_client.get(
    f"/endpoints/{endpoint_id}",
  )

  assert get_response.status_code == 200
  assert get_response.json() == created_endpoint

def test_manual_check_persists_health_result(
  integration_client,
  monkeypatch,
):
  endpoint_data = {
    "name": "Integration Test API",
    "url": "https://example.com/api",
    "method": "GET",
  }

  create_response = integration_client.post(
    "/endpoints",
    json=endpoint_data,
  )

  assert create_response.status_code == 201

  endpoint_id = create_response.json()["id"]

  mock_check_url = AsyncMock(
    return_value={
      "status_code": 200,
      "response_time": 0.125,
    }
  )

  monkeypatch.setattr(
    main_module,
    "check_url",
    mock_check_url,
  )

  check_response = integration_client.post(
    f"/endpoints/{endpoint_id}/check",
  )

  assert check_response.status_code == 200

  health_result = check_response.json()

  assert health_result["status"] == "operational"
  assert health_result["latency_ms"] == 125
  assert health_result["status_code"] == 200

  mock_check_url.assert_awaited_once_with(
    endpoint_data["url"]
  )

  stored_endpoint = storage_module.get_endpoint(
    endpoint_id
  )

  assert stored_endpoint["health"]["status"] == "operational"
  assert stored_endpoint["health"]["latency_ms"] == 125
  assert stored_endpoint["health"]["status_code"] == 200

  history = storage_module.list_health_checks(
    endpoint_id
  )

  assert len(history) == 1
  assert history[0]["status"] == "operational"
  assert history[0]["latency_ms"] == 125
  assert history[0]["status_code"] == 200

def test_manual_check_history_is_available_through_api(
  integration_client,
  monkeypatch,
):
  endpoint_data = {
    "name": "History Integration API",
    "url": "https://example.com/history",
    "method": "GET",
  }

  create_response = integration_client.post(
    "/endpoints",
    json=endpoint_data,
  )

  assert create_response.status_code == 201

  endpoint_id = create_response.json()["id"]

  monkeypatch.setattr(
    main_module,
    "check_url",
    AsyncMock(
      return_value={
        "status_code": 200,
        "response_time": 0.125,
      }
    ),
  )

  check_response = integration_client.post(
    f"/endpoints/{endpoint_id}/check",
  )

  assert check_response.status_code == 200

  history_response = integration_client.get(
    f"/endpoints/{endpoint_id}/history",
  )

  assert history_response.status_code == 200

  history = history_response.json()

  assert len(history) == 1
  assert history[0]["endpoint_id"] == endpoint_id
  assert history[0]["status"] == "operational"
  assert history[0]["latency_ms"] == 125
  assert history[0]["status_code"] == 200

def test_history_for_nonexistent_endpoint_returns_404(
  integration_client,
):
  response = integration_client.get(
    "/endpoints/999999/history",
  )

  assert response.status_code == 404
  assert response.json() == {
    "error": {
      "code": "ENDPOINT_NOT_FOUND",
      "message": "Endpoint not found",
    }
  }
