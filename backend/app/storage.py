from datetime import datetime, timezone
from pathlib import Path

from app.database import get_connection, initialize_database


def _serialize_endpoint(row) -> dict:
  endpoint = {
    "id": row["id"],
    "name": row["name"],
    "url": row["url"],
    "method": row["method"],
  }

  if row["last_checked_at"] is not None:
    endpoint["health"] = {
      "status": row["last_status"],
      "latency_ms": row["last_latency_ms"],
      "status_code": row["last_status_code"],
      "error": row["last_error"],
      "last_checked_at": row["last_checked_at"],
    }

  return endpoint

def create_endpoint(
  endpoint_data: dict,
  *,
  database_path: str | Path | None = None
):
  initialize_database(database_path)

  with get_connection(database_path) as connection:
    cursor = connection.execute(
      """
      INSERT INTO endpoints (name, url, method)
      VALUES (?, ?, ?)
      """,
      (
        endpoint_data["name"],
        str(endpoint_data["url"]),
        endpoint_data["method"],
      ),
    )

    row = connection.execute(
      "SELECT * FROM endpoints WHERE id = ?",
      (cursor.lastrowid,),
    ).fetchone()

  return _serialize_endpoint(row)

def list_endpoints(
  *,
  database_path: str | Path | None = None,
):
  initialize_database(database_path)

  with get_connection(database_path) as connection:
    rows = connection.execute(
      "SELECT * FROM endpoints ORDER BY id"
    ).fetchall()

  return [_serialize_endpoint(row) for row in rows]

def get_endpoint(
  endpoint_id: int,
  *,
  database_path: str | Path | None = None
):
  initialize_database(database_path)

  with get_connection(database_path) as connection:
    row = connection.execute(
      "SELECT * FROM endpoints WHERE id = ?",
      (endpoint_id,),
    ).fetchone()

  if row is None:
    return None
  return _serialize_endpoint(row)

def update_endpoint(
  endpoint_id: int,
  updates: dict,
  *,
  database_path: str | Path | None = None,
):
  initialize_database(database_path)

  allowed_fields = {"name", "url", "method"}
  values = {
    field: str(value) if field == "url" else value
    for field, value in updates.items()
    if field in allowed_fields
  }

  if not values:
    return get_endpoint(
      endpoint_id,
      database_path=database_path,
    )
  
  assignments = ", ".join(
    f"{field} = ?" for field in values
  )

  with get_connection(database_path) as connection:
    cursor = connection.execute(
      f"UPDATE endpoints SET {assignments} WHERE id = ?",
      (*values.values(), endpoint_id),
    )

    if cursor.rowcount == 0:
      return None
    row = connection.execute(
      "SELECT * FROM endpoints WHERE id = ?",
      (endpoint_id,),
    ).fetchone()

  return _serialize_endpoint(row)

def update_endpoint_health(
  endpoint_id: int,
  health: dict,
  *,
  database_path: str | Path | None = None,
):
  initialize_database(database_path)

  checked_at = datetime.now(timezone.utc).isoformat()  # noqa: UP017

  with get_connection(database_path) as connection:
    cursor = connection.execute(
      """
      UPDATE endpoints
      SET last_status = ?,
          last_latency_ms = ?,
          last_status_code = ?,
          last_error = ?,
          last_checked_at = ?
      WHERE id = ?
      """,
      (
        health["status"],
        health["latency_ms"],
        health.get("status_code"),
        health.get("error"),
        checked_at,
        endpoint_id,
      ),
    )

    if cursor.rowcount == 0:
      return None
    row = connection.execute(
      "SELECT * FROM endpoints WHERE id = ?",
      (endpoint_id,),
    ).fetchone()

  return _serialize_endpoint(row)

def record_health_check(
  endpoint_id: int,
  health: dict,
  *,
  database_path: str | Path | None = None,
) -> dict | None:
  initialize_database(database_path)

  checked_at = datetime.now(timezone.utc).isoformat()  # noqa: UP017

  with get_connection(database_path) as connection:
    endpoint = connection.execute(
      """
      SELECT name, url
      FROM endpoints
      WHERE id = ?
      """,
      (endpoint_id,),
    ).fetchone()

    if endpoint is None:
      return None
    cursor = connection.execute(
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
        endpoint["name"],
        endpoint["url"],
        health["status"],
        health["latency_ms"],
        health.get("status_code"),
        health.get("error"),
        checked_at,
      )
    )

    row = connection.execute(
      "SELECT * FROM health_checks WHERE id = ?",
      (cursor.lastrowid,),
    ).fetchone()
    return dict(row)
  #* List Health Checks
def list_health_checks(
  endpoint_id: int,
  *,
  limit: int = 100,
  database_path: str | Path | None = None,
) -> list[dict]:
  initialize_database(database_path)

  with get_connection(database_path) as connection:
    rows = connection.execute(
      """
      SELECT *
      FROM health_checks
      WHERE endpoint_id = ?
      ORDER BY checked_at ASC, id ASC
      LIMIT ?
      """,
      (endpoint_id, limit),
    ).fetchall()

  return [dict(row) for row in rows]

def get_endpoint_uptime(
  endpoint_id: int,
  *,
  database_path: str | Path | None = None
) -> dict | None:
  initialize_database(database_path)

  with get_connection(database_path) as connection:
    endpoint = connection.execute(
      "SELECT id FROM endpoints WHERE id = ?",
      (endpoint_id,),
    ).fetchone()

    if endpoint is None:
      return None
    row = connection.execute(
      """
      SELECT
        COUNT(*) AS total_checks,
        SUM(
          CASE
            WHEN status IN ('operational', 'slow') THEN 1
            ELSE 0
          END
        ) AS successful_checks,
        SUM(
          CASE
            WHEN status = 'down' THEN 1
            ELSE 0
          END
        ) AS failed_checks,
        SUM(
          CASE
            WHEN status = 'unknown' THEN 1
            ELSE 0
          END
        ) AS unknown_checks
      FROM health_checks
      WHERE endpoint_id = ?
      """,
      (endpoint_id,),
    ).fetchone()

  total_checks = row["total_checks"]
  successful_checks = row["successful_checks"] or 0
  failed_checks = row["failed_checks"] or 0
  unknown_checks = row["unknown_checks"] or 0
  classified_checks = successful_checks + failed_checks

  uptime_percentage = (
    successful_checks / classified_checks * 100
    if classified_checks > 0
    else 0.0
  )

  return {
    "endpoint_id": endpoint_id,
    "successful_checks": successful_checks,
    "failed_checks": failed_checks,
    "unknown_checks": unknown_checks,
    "total_checks": total_checks,
    "classified_checks": classified_checks,
    "uptime_percentage": round(uptime_percentage, 2)
  }

def delete_endpoint(
  endpoint_id: int,
  *,
  database_path: str | Path | None = None,
):
  initialize_database(database_path)

  with get_connection(database_path) as connection:
    cursor = connection.execute(
      "DELETE FROM endpoints WHERE id = ?",
      (endpoint_id,),
    )

  return cursor.rowcount > 0
