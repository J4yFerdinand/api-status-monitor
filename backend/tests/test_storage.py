from app.database import get_connection  # noqa: I001
from app.storage import(
  create_endpoint,
  delete_endpoint,
  get_endpoint,
  get_endpoint_response_times,
  get_endpoint_uptime,
  list_endpoints,
  list_health_checks,
  record_health_check,
  update_endpoint,
  update_endpoint_health,
)


def test_endpoint_crud_uses_temporary_database(tmp_path):
  database_path = tmp_path / "storage_test.db"

  endpoint = create_endpoint(
    {
      "name": "GitHub API",
      "url": "https://api.github.com",
      "method": "GET",
    },
    database_path=database_path,
  )

  endpoint_id = endpoint["id"]

  assert endpoint["name"] == "GitHub API"
  assert get_endpoint(
    endpoint_id,
    database_path=database_path,
  ) == endpoint

  updated_endpoint = update_endpoint(
    endpoint_id,
    {"name": "GitHub API v2"},
    database_path=database_path,
  )

  assert updated_endpoint["name"] == "GitHub API v2"
  assert len(
    list_endpoints(database_path=database_path)
  ) == 1

  assert delete_endpoint(
    endpoint_id,
    database_path=database_path,
  ) is True

  assert get_endpoint(
    endpoint_id,
    database_path=database_path,
  ) is None

  assert delete_endpoint(
    endpoint_id,
    database_path=database_path,
  ) is False

def test_endpoint_health_persists_between_connections(tmp_path):
  database_path = tmp_path / "health_test.db"

  endpoint = create_endpoint(
    {
      "name": "GitHub API",
      "url": "https://api.github.com",
      "method": "GET",
    },
    database_path=database_path,
  )

  endpoint_id = endpoint["id"]

  update_endpoint_health(
    endpoint_id,
    {
      "status": "operational",
      "latency_ms": 142,
      "status_code": 200,
      "error": None,
    },
    database_path=database_path,
  )

  # * get_endpoint opens a new connection
  stored_endpoint = get_endpoint(
    endpoint_id,
    database_path=database_path,
  )

  assert stored_endpoint["health"]["status"] == "operational"
  assert stored_endpoint["health"]["latency_ms"] == 142
  assert stored_endpoint["health"]["status_code"] == 200
  assert stored_endpoint["health"]["error"] is None
  assert stored_endpoint["health"]["last_checked_at"]

def test_storage_does_not_mix_separate_databases(tmp_path):
  first_database = tmp_path / "first.db"
  second_database = tmp_path / "second.db"

  create_endpoint(
    {
      "name": "First endpoint",
      "url": "https://example.com",
      "method": "GET",
    },
    database_path=first_database
  )

  assert len(
    list_endpoints(database_path=first_database)
  ) == 1

  assert list_endpoints(database_path=second_database) == []

def test_storage_keeps_database_after_reinitialization(tmp_path):
  database_path = tmp_path / "persistence_test.db"

  endpoint = create_endpoint(
    {
      "name": "Persistence endpoint",
      "url": "https://example.com",
      "method": "GET",
    },
    database_path=database_path,
  )

  # * We check directly the register is in SQLite.
  with get_connection(database_path) as connection:
    row = connection.execute(
      "SELECT name FROM endpoints WHERE id = ?",
      (endpoint["id"],),
    ).fetchone()

  assert row is not None
  assert row["name"] == "Persistence endpoint"

  # * A new operation can recover the register.
  stored_endpoint = get_endpoint(
    endpoint["id"],
    database_path=database_path
  )

  assert stored_endpoint["name"] == "Persistence endpoint"

def test_record_health_check_persists_between_connections(tmp_path):
  database_path = tmp_path / "history_test.db"

  endpoint = create_endpoint(
    {
      "name": "GitHub API",
      "url": "https://api.github.com",
      "method": "GET",
    },
    database_path=database_path,
  )

  health = {
    "status": "operational",
    "latency_ms": 142,
    "status_code": 200,
    "error": None,
  }

  recorded_check = record_health_check(
    endpoint["id"],
    health,
    database_path=database_path,
  )

  assert recorded_check is not None
  assert recorded_check["endpoint_id"] == endpoint["id"]
  assert recorded_check["endpoint_name"] == "GitHub API"
  assert recorded_check["endpoint_url"] == "https://api.github.com"
  assert recorded_check["status"] == "operational"
  assert recorded_check["latency_ms"] == 142
  assert recorded_check["error"] is None
  assert recorded_check["checked_at"]

  # * Verify persistence through a separate connection.
  with get_connection(database_path) as connection:
    stored_check = connection.execute(
      "SELECT * FROM health_checks WHERE id = ?",
      (recorded_check["id"],),
    ).fetchone()

  assert stored_check is not None
  assert stored_check["endpoint_id"] == endpoint["id"]
  assert stored_check["latency_ms"] == 142

def test_record_health_check_returns_none_for_missing_endpoint(tmp_path):
  database_path = tmp_path / "missing_endpoint.db"

  recorded_check = record_health_check(
    999,
    {
      "status": "operational",
      "latency_ms": 142,
      "status_code": 200,
      "error": None,
    },
    database_path=database_path,
  )

  assert recorded_check is None

  with get_connection(database_path) as connection:
    history_count = connection.execute(
      "SELECT COUNT(*) AS total FROM health_checks"
    ).fetchone()["total"]

  assert history_count == 0

def test_list_health_checks_returns_empty_list_for_endpoint_without_history(
  tmp_path,
):
  database_path = tmp_path / "empty_history.db"

  endpoint = create_endpoint(
    {
      "name": "GitHub API",
      "url": "https://api.github.com",
      "method": "GET",
    },
    database_path=database_path,
  )

  history = list_health_checks(
    endpoint["id"],
    database_path=database_path,
  )

  assert history == []

def test_list_health_checks_orders_records_and_applies_limit(
  tmp_path,
):
  database_path = tmp_path / "ordered_history.db"

  endpoint = create_endpoint(
    {
      "name": "GitHub API",
      "url": "https://api.github.com",
      "method": "GET",
    },
    database_path=database_path,
  )

  with get_connection(database_path) as connection:
    for latency_ms, checked_at in [
      (300, "2026-10-16T12:03:00+00:00"),
      (100, "2026-10-16T12:01:00+00:00"),
      (200, "2026-10-16T12:02:00+00:00"),
    ]:
      connection.execute(
        """
        INSERT INTO health_checks (
          endpoint_id,
          endpoint_name,
          endpoint_url,
          status,
          latency_ms,
          status_code,
          error,
          checked_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
          endpoint["id"],
          endpoint["name"],
          endpoint["url"],
          "operational",
          latency_ms,
          200,
          None,
          checked_at,
        ),
      )

  history = list_health_checks(
    endpoint["id"],
    limit=2,
    database_path=database_path,
  )

  assert len(history) == 2
  assert [item["latency_ms"] for item in history] == [100, 200]
  assert [
    item["checked_at"] for item in history
  ] == [
    "2026-10-16T12:01:00+00:00",
    "2026-10-16T12:02:00+00:00",
  ]

def test_get_endpoint_uptime_calculates_successful_checks(tmp_path):
  database_path = tmp_path / "uptime_test.db"

  endpoint = create_endpoint(
    {
      "name": "Uptime API",
      "url": "https://example.com",
      "method": "GET",
    },
    database_path=database_path
  )

  statuses = [
    "operational",
    "operational",
    "slow",
    "down",
    "unknown",
  ]

  for status in statuses:
    record_health_check(
      endpoint["id"],
      {
        "status": status,
        "latency_ms": 100,
        "status_code": 200 if status in {"operational", "slow"} else None,
        "error": None,
      },
      database_path=database_path,
    )

  uptime = get_endpoint_uptime(
    endpoint["id"],
    database_path=database_path,
  )

  assert uptime == {
    "endpoint_id": endpoint["id"],
    "successful_checks": 3,
    "failed_checks": 1,
    "unknown_checks": 1,
    "total_checks": 5,
    "classified_checks": 4,
    "uptime_percentage": 75.0,
  }

def test_get_endpoint_uptime_returns_zero_without_history(tmp_path):
  database_path = tmp_path / "empty_uptime.db"

  endpoint = create_endpoint(
    {
      "name": "Empty API",
      "url": "https://example.com",
      "method": "GET",
    },
    database_path=database_path
  )

  uptime = get_endpoint_uptime(
    endpoint["id"],
    database_path=database_path,
  )

  assert uptime == {
    "endpoint_id": endpoint["id"],
    "successful_checks": 0,
    "failed_checks": 0,
    "unknown_checks": 0,
    "total_checks": 0,
    "classified_checks": 0,
    "uptime_percentage": 0.0,
  }

def test_get_endpoint_uptime_excludes_unknown_checks(tmp_path):
  database_path = tmp_path / "unknown_uptime.db"

  endpoint = create_endpoint(
    {
      "name": "Unknown API",
      "url": "https://example.com",
      "method": "GET",
    },
    database_path=database_path
  )

  for _  in range(3):
    record_health_check(
      endpoint["id"],
      {
        "status": "unknown",
        "latency_ms": 0,
        "status_code": None,
        "error": "Unable to determine status",
      },
      database_path=database_path,
    )

  uptime = get_endpoint_uptime(
    endpoint["id"],
    database_path=database_path,
  )

  assert uptime is not None
  assert uptime["unknown_checks"] == 3
  assert uptime["total_checks"] == 3
  assert uptime["classified_checks"] == 0
  assert uptime["uptime_percentage"] == 0.0

def test_get_endpoint_uptime_returns_none_for_missing_endpoint(tmp_path):
  database_path = tmp_path / "missing_uptime.db"

  uptime = get_endpoint_uptime(
    999,
    database_path=database_path
  )

  assert uptime is None

def test_get_endpoint_uptime_does_not_mix_endpoints(tmp_path):
  database_path = tmp_path / "separate_uptime.db"

  first_endpoint = create_endpoint(
    {
      "name": "First API",
      "url": "https://first.example.com",
      "method": "GET",
    },
    database_path=database_path,
  )

  second_endpoint = create_endpoint(
    {
      "name": "First API",
      "url": "https://second.example.com",
      "method": "GET",
    },
    database_path=database_path,
  )

  record_health_check(
    first_endpoint["id"],
    {
      "status": "operational",
      "latency_ms": 100,
      "status_code": 200,
      "error": None,
    },
    database_path=database_path,
  )

  record_health_check(
    second_endpoint["id"],
    {
      "status": "down",
      "latency_ms": 0,
      "status_code": None,
      "error": "Connection failed",
    },
    database_path=database_path,
  )

  uptime = get_endpoint_uptime(
    first_endpoint["id"],
    database_path=database_path,
  )

  assert uptime is not None
  assert uptime["successful_checks"] == 1
  assert uptime["failed_checks"] == 0
  assert uptime["uptime_percentage"] == 100.0

def test_get_endpoint_response_times_calculates_metrics_and_series(
  tmp_path,
):
  database_path = tmp_path / "response_times.db"

  endpoint = create_endpoint(
    {
      "name": "Metrics API",
      "url": "https://example.com",
      "method": "GET",
    },
    database_path=database_path,
  )

  checks = [
    ("operational", 100, "2026-10-16T12:00:00+00:00"),
    ("unknown", 999, "2026-10-16T12:01:00+00:00"),
    ("slow", 200, "2026-10-16T12:02:00+00:00"),
    ("down", 300, "2026-10-16T12:03:00+00:00"),
  ]

  with get_connection(database_path) as connection:
    for status, latency_ms, checked_at in checks:
      connection.execute(
        """
        INSERT INTO health_checks (
          endpoint_id,
          endpoint_name,
          endpoint_url,
          status,
          latency_ms,
          status_code,
          error,
          checked_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
          endpoint["id"],
          endpoint["name"],
          endpoint["url"],
          status,
          latency_ms,
          200 if status in {"operational", "slow"} else None,
          None,
          checked_at,
        ),
      )

  result = get_endpoint_response_times(
    endpoint["id"],
    database_path=database_path,
  )

  assert result == {
    "endpoint_id": endpoint["id"],
    "average_latency_ms": 200.0,
    "min_latency_ms": 100,
    "max_latency_ms": 300,
    "count": 3,
    "series": [
      {
        "checked_at": "2026-10-16T12:00:00+00:00",
        "latency_ms": 100,
      },
      {
        "checked_at": "2026-10-16T12:02:00+00:00",
        "latency_ms": 200,
      },
      {
        "checked_at": "2026-10-16T12:03:00+00:00",
        "latency_ms": 300,
      },
    ],
  }

def test_get_endpoint_response_times_returns_empty_metrics(
  tmp_path,
):
  database_path = tmp_path / "empty_response_times.db"

  endpoint = create_endpoint(
    {
      "name": "Empty API",
      "url": "https://example.com",
      "method": "GET",
    },
    database_path=database_path,
  )

  result = get_endpoint_response_times(
    endpoint["id"],
    database_path=database_path,
  )

  assert result == {
    "endpoint_id": endpoint["id"],
    "average_latency_ms": None,
    "min_latency_ms": None,
    "max_latency_ms": None,
    "count": 0,
    "series": [],
  }

def test_get_endpoint_response_times_returns_empty_metrics_when_all_checks_are_unknown(
  tmp_path,
):
  database_path = tmp_path / "unknown_response_time.db"

  endpoint = create_endpoint(
    {
      "name": "Unknown API",
      "url": "https://example.com",
      "method": "GET",
    },
    database_path=database_path,
  )

  record_health_check(
    endpoint["id"],
    {
      "status": "unknown",
      "latency_ms": 0,
      "status_code": None,
      "error": "Unable to determine status",
    },
    database_path=database_path,
  )

  result = get_endpoint_response_times(
    endpoint["id"],
    database_path=database_path,
  )

  assert result == {
    "endpoint_id": endpoint["id"],
    "average_latency_ms": None,
    "min_latency_ms": None,
    "max_latency_ms": None,
    "count": 0,
    "series": [],
  }

def test_get_endpoint_response_times_returns_none_for_missing_endpoint(
  tmp_path,
):
  database_path = tmp_path / "missing_response_times.db"

  result = get_endpoint_response_times(
    999,
    database_path=database_path,
  )

  assert result is None
