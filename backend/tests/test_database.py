from app.database import (
  check_database_connection,
  get_connection,
  initialize_database,
)


def test_initialize_database_creates_tables_and_index(tmp_path):
  database_path = tmp_path / "test.db"

  initialize_database(database_path)

  with get_connection(database_path) as connection:
    tables = {
      row["name"]
      for row in connection.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type='table'
        """
      )
    }

    indexes = {
      row["name"]
      for row in connection.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type='index'
        """
      )
    }

  assert "endpoints" in tables
  assert "health_checks" in tables
  assert "idx_health_checks_endpoint_checked_at" in indexes

def test_initialize_database_preserves_existing_data(tmp_path):
  database_path = tmp_path / "test.db"

  initialize_database(database_path)

  with get_connection(database_path) as connection:
    connection.execute(
      """
      INSERT INTO endpoints (name, url, method)
      VALUES (?, ?, ?)
      """,
      ("GitHub API", "https://api.github.com", "GET"),
    )

  initialize_database(database_path)

  with get_connection(database_path) as connection:
    endpoint = connection.execute(
      "SELECT * FROM endpoints WHERE id = 1"
    ).fetchone()

  assert endpoint is not None
  assert endpoint["name"] == "GitHub API"
  assert endpoint["url"] == "https://api.github.com"

def test_deleting_endpoint_preserves_health_check_history(
  tmp_path,
):
  database_path = tmp_path / "test.db"

  initialize_database(database_path)

  with get_connection(database_path) as connection:
    cursor = connection.execute(
      """
      INSERT INTO endpoints (name, url, method)
      VALUES (?, ?, ?)
      """,
      ("GitHub API", "https://api.github.com", "GET"),
    )
    endpoint_id = cursor.lastrowid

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
        endpoint_id,
        "GitHub API",
        "https://api.github.com",
        "operational",
        142,
        200,
        None,
        "2026-10-11T12:00:00+00:00",
      ),
    )

  with get_connection(database_path) as connection:
    connection.execute(
      "DELETE FROM endpoints WHERE id = ?",
      (endpoint_id,),
    )

  with get_connection(database_path) as connection:
    history = connection.execute(
      "SELECT * FROM health_checks"
    ).fetchone()

  assert history is not None
  assert history["endpoint_id"] is None
  assert history["endpoint_name"] == "GitHub API"
  assert history["latency_ms"] == 142
  assert history["status_code"] == 200

def test_check_database_connection_returns_false_when_missing(
  tmp_path,
):
  database_path = tmp_path / "missing.db"

  result = check_database_connection(database_path)

  assert result is False
  assert not database_path.exists()

def test_check_database_connection_returns_true_when_available(
  tmp_path,
):
  database_path = tmp_path / "test.db"

  initialize_database(database_path)

  result = check_database_connection(database_path)

  assert result is True

def test_check_database_connection_returns_false_for_invalid_database(
  tmp_path,
):
  database_path = tmp_path / "invalid.db"
  database_path.write_text("not a valid SQLite database")

  result = check_database_connection(database_path)

  assert result is False
