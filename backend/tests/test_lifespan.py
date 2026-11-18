import asyncio
import logging
import threading

from fastapi.testclient import TestClient

import app.main as main_module


def test_lifespan_does_not_start_monitor_when_disabled(
  monkeypatch,
  caplog,
):
  caplog.set_level(logging.INFO, logger="app.main")

  monitor_started = False

  async def fake_monitor():
    nonlocal monitor_started
    monitor_started = True

  monkeypatch.setattr(
    main_module.settings,
    "disable_monitor",
    True,
  )
  monkeypatch.setattr(main_module, "monitor", fake_monitor)

  with TestClient(main_module.app) as client:
    response = client.get("/health")

    assert response.status_code == 200

  assert monitor_started is False

  assert any(
    record.name == "app.main"
    and record.getMessage() == "Application started"
    and record.levelno == logging.INFO
    for record in caplog.records
  )

def test_lifespan_starts_and_cancels_monitor_by_default(monkeypatch):
  monitor_started = threading.Event()
  monitor_cancelled = threading.Event()

  async def fake_monitor():
    monitor_started.set()

    try:
      await asyncio.Event().wait()
    except asyncio.CancelledError:
      monitor_cancelled.set()
      raise

  monkeypatch.delenv("API_STATUS_MONITOR_DISABLE_MONITOR", raising=False)
  monkeypatch.setattr(main_module, "monitor", fake_monitor)

  with TestClient(main_module.app) as client:
    response = client.get("/health")

    assert response.status_code == 200
    assert monitor_started.wait(timeout=2)

  assert monitor_cancelled.wait(timeout=2)
