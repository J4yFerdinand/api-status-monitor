import pytest

import app.metrics as metrics_module


@pytest.fixture
def metrics(monkeypatch):
  initial_metrics = {
    "checks_total": 0,
    "checks_successful_total": 0,
    "checks_failed_total": 0,
    "checks_unknown_total": 0,
    "check_duration_seconds_sum": 0.0,
    "check_duration_seconds_count": 0,
    "monitor_running": 0,
  }

  monkeypatch.setattr(
    metrics_module,
    "_metrics",
    initial_metrics,
  )

  return metrics_module


def test_record_check_counts_successful_checks(metrics):
  metrics.record_check("operational", 0.5)
  metrics.record_check("slow", 1.5)

  result = metrics.get_metrics()

  assert result["checks_total"] == 2
  assert result["checks_successful_total"] == 2
  assert result["checks_failed_total"] == 0
  assert result["checks_unknown_total"] == 0


def test_record_check_counts_failed_checks(metrics):
  metrics.record_check("down", 0.5)

  result = metrics.get_metrics()

  assert result["checks_total"] == 1
  assert result["checks_failed_total"] == 1


def test_record_check_counts_unknown_checks(metrics):
  metrics.record_check("unknown", 0.5)

  result = metrics.get_metrics()

  assert result["checks_total"] == 1
  assert result["checks_unknown_total"] == 1


def test_record_check_accumulates_duration(metrics):
  metrics.record_check("operational", 0.5)
  metrics.record_check("down", 1.5)

  result = metrics.get_metrics()

  assert result["check_duration_seconds_sum"] == 2.0
  assert result["check_duration_seconds_count"] == 2


def test_set_monitor_running_updates_state(metrics):
  metrics.set_monitor_running(True)

  assert metrics.get_metrics()["monitor_running"] == 1

  metrics.set_monitor_running(False)

  assert metrics.get_metrics()["monitor_running"] == 0


def test_render_metrics_returns_prometheus_format(metrics):
  metrics.record_check("operational", 0.5)

  output = metrics.render_metrics()

  assert "# TYPE checks_total counter" in output
  assert "checks_total 1" in output
  assert "checks_successful_total 1" in output
  assert "check_duration_seconds_sum 0.5" in output
  assert "check_duration_seconds_count 1" in output
  assert "# TYPE monitor_running gauge" in output
