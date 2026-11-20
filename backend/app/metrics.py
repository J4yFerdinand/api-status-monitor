import threading

_lock = threading.Lock()

_metrics = {
  "checks_total": 0,
  "checks_successful_total": 0,
  "checks_failed_total": 0,
  "checks_unknown_total": 0,
  "check_duration_seconds_sum": 0.0,
  "check_duration_seconds_count": 0,
  "monitor_running": 0,
}


def record_check(status: str, duration: float) -> None:
  with _lock:
    _metrics["checks_total"] += 1

    if status in ("operational", "slow"):
      _metrics["checks_successful_total"] += 1
    elif status == "down":
      _metrics["checks_failed_total"] += 1
    else:
      _metrics["checks_unknown_total"] += 1

    _metrics["check_duration_seconds_sum"] += duration
    _metrics["check_duration_seconds_count"] += 1

def set_monitor_running(running: bool) -> None:
  with _lock:
    _metrics["monitor_running"] = int(running)
  
def get_metrics() -> dict:
  with _lock:
    return _metrics.copy()
  
def render_metrics() -> str:
  metrics = get_metrics()

  return "\n".join([
    "# HELP checks_total Total number of HTTP checks.",
    "# TYPE checks_total counter",
    f"checks_total {metrics['checks_total']}",
    "# HELP checks_successful_total Successful HTTP checks.",
    "# TYPE checks_successful_total counter",
    f"checks_successful_total {metrics['checks_successful_total']}",
    "# HELP checks_failed_total Failed HTTP checks.",
    "# TYPE checks_failed_total counter",
    f"checks_failed_total {metrics['checks_failed_total']}",
    "# HELP checks_unknown_total HTTP checks with unknown status.",
    "# TYPE checks_unknown_total counter",
    f"checks_unknown_total {metrics['checks_unknown_total']}",
    "# HELP check_duration_seconds Duration of completed HTTP checks.",
    "# TYPE check_duration_seconds summary",
    f"check_duration_seconds_sum {metrics['check_duration_seconds_sum']}",
    f"check_duration_seconds_count {metrics['check_duration_seconds_count']}",
    "# HELP monitor_running Whether the monitoring loop is running.",
    "# TYPE monitor_running gauge",
    f"monitor_running {metrics['monitor_running']}",
    "",
  ])
