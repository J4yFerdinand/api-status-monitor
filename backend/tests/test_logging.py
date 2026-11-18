
import asyncio
import logging
from unittest.mock import AsyncMock, Mock

import pytest

import app.monitor as monitor_module
from app.logging_config import configure_logging


def test_configure_logging_uses_expected_configuration(monkeypatch):
  mock_basic_config = Mock()

  monkeypatch.setattr(
    logging,
    "basicConfig",
    mock_basic_config,
  )

  configure_logging()

  mock_basic_config.assert_called_once_with(
    level=logging.INFO,
    format=(
      "%(asctime)s | %(levelname)s | "
      "%(name)s | %(message)s"
    ),
    datefmt="%Y-%m-%d %H:%M:%S",
  )

def test_monitor_logs_activity_and_cancellation(
  monkeypatch,
  caplog,
):
  caplog.set_level(logging.DEBUG, logger="app.monitor")

  endpoint = {
    "id": 1,
    "name": "Example API",
    "url": "https://example.com",
  }

  monkeypatch.setattr(
    monitor_module,
    "list_endpoints",
    Mock(return_value=[endpoint]),
  )

  monkeypatch.setattr(
    monitor_module,
    "check_url",
    AsyncMock(
      return_value={
        "status_code": 200,
        "response_time": 0.125,
      }
    ),
  )

  monkeypatch.setattr(
    monitor_module,
    "update_endpoint_health",
    Mock(),
  )

  monkeypatch.setattr(
    monitor_module,
    "record_health_check",
    Mock(),
  )

  monkeypatch.setattr(
    monitor_module.asyncio,
    "sleep",
    AsyncMock(side_effect=asyncio.CancelledError),
  )

  with pytest.raises(asyncio.CancelledError):
    asyncio.run(monitor_module.monitor())

  messages = [
    record.getMessage()
    for record in caplog.records
    if record.name == "app.monitor"
  ]

  assert "Monitor started" in messages
  assert "Checking Example API..." in messages
  assert "Waiting for next monitoring cycle..." in messages
  assert "Monitor cancelled." in messages
  assert any(
    message.startswith("Health check result:")
    for message in messages
  )

def test_monitor_logs_endpoint_failure_as_warning(
  monkeypatch,
  caplog,
):
  caplog.set_level(logging.WARNING, logger="app.monitor")

  endpoint = {
    "id": 1,
    "name": "Example API",
    "url": "https://example.com",
  }

  monkeypatch.setattr(
    monitor_module,
    "list_endpoints",
    Mock(return_value=[endpoint]),
  )

  monkeypatch.setattr(
    monitor_module,
    "check_url",
    AsyncMock(
      return_value={
        "status_code": None,
        "response_time": 5.0,
        "error": "timeout",
      }
    ),
  )

  monkeypatch.setattr(
    monitor_module,
    "update_endpoint_health",
    Mock(),
  )

  monkeypatch.setattr(
    monitor_module,
    "record_health_check",
    Mock(),
  )

  monkeypatch.setattr(
    monitor_module.asyncio,
    "sleep",
    AsyncMock(side_effect=asyncio.CancelledError),
  )

  with pytest.raises(asyncio.CancelledError):
    asyncio.run(monitor_module.monitor())

  warning_records = [
    record
    for record in caplog.records
    if record.name == "app.monitor"
    and record.levelno == logging.WARNING
  ]

  assert len(warning_records) == 1
  assert "Endpoint Example API is down" in (
    warning_records[0].getMessage()
  )
  assert "timeout" in warning_records[0].getMessage()

def test_monitor_logs_unexpected_error_with_traceback(
  monkeypatch,
  caplog,
):
  caplog.set_level(logging.ERROR, logger="app.monitor")

  monkeypatch.setattr(
    monitor_module,
    "list_endpoints",
    Mock(side_effect=RuntimeError("Unexpected database failure")),
  )

  with pytest.raises(
    RuntimeError,
    match="Unexpected database failure",
  ):
    asyncio.run(monitor_module.monitor())

  error_records = [
    record
    for record in caplog.records
    if record.name == "app.monitor"
    and record.levelno == logging.ERROR
  ]

  assert len(error_records) == 1
  assert (
    error_records[0].getMessage()
    == "Unexpected error in monitoring cycle"
  )
  assert error_records[0].exc_info is not None
  assert isinstance(error_records[0].exc_info[1], RuntimeError)
