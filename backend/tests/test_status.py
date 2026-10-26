import pytest

from app.status import build_health_result, classify_status


@pytest.mark.parametrize(
  ("status_code", "latency", "error", "expected"),
  [
    (200, 0.5, None, "operational"),
    (200, 1.0, None, "slow"),
    (200, 1.5, None, "slow"),
    (299, 0.5, None, "operational"),
    (301, 0.5, None, "unknown"),
    (399, 0.5, None, "unknown"),
    (400, 0.5, None, "down"),
    (599, 0.5, None, "down"),
    (200, 0.5, "timeout", "down"),
    (200, 0.5, "connection_error", "down"),
    (None, 0.5, "invalid_response", "down"),
  ],
)
def test_classify_status(
  status_code,
  latency,
  error,
  expected,
):
  result = classify_status(
    status_code=status_code,
    latency=latency,
    error=error,
  )

  assert result == expected

def test_build_health_result_converts_latency_to_milliseconds():
  result = build_health_result({
    "status_code": 200,
    "response_time": 0.125,
  })

  assert result == {
    "status": "operational",
    "latency_ms": 125,
    "status_code": 200,
  }

def test_build_health_result_includes_error_when_present():
  result = build_health_result({
    "status_code": None,
    "response_time": 0.5,
    "error": "timeout",
  })

  assert result == {
    "status": "down",
    "latency_ms": 500,
    "status_code": None,
    "error": "timeout",
  }

def test_build_health_result_omits_error_when_absent():
  result = build_health_result({
    "status_code": 503,
    "response_time": 0.2,
  })

  assert result == {
    "status": "down",
    "latency_ms": 200,
    "status_code": 503,
  }
