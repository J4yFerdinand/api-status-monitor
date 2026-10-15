from app.database import get_connection  # noqa: I001
from app.storage import(
  create_endpoint,
  delete_endpoint,
  get_endpoint,
  list_endpoints,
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
