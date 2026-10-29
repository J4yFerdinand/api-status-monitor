import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator  # noqa: UP035

DEFAULT_DATABASE_PATH = (
  Path(__file__).resolve().parent.parent
  / "data"
  / "api_status_monitor.db"
)

DATABASE_PATH = Path(
  os.environ.get(
    "API_STATUS_MONITOR_DB_PATH",
    str(DEFAULT_DATABASE_PATH),
  )
)

@contextmanager
def get_connection(
  database_path: str | Path | None = None,
) -> Iterator[sqlite3.Connection]:
  path = str(
    DATABASE_PATH if database_path is None else database_path
  )

  if path != ":memory:":
    Path(path).parent.mkdir(parents=True, exist_ok=True)

  connection = sqlite3.connect(path)
  connection.row_factory = sqlite3.Row
  connection.execute("PRAGMA foreign_keys = ON")

  try:
    yield connection
    connection.commit()
  except BaseException:
    connection.rollback()
    raise
  finally:
    connection.close()

def initialize_database(
  database_path: str | Path | None = None,
) -> None:
  with get_connection(database_path) as connection:
    connection.executescript(
      """
      CREATE TABLE IF NOT EXISTS endpoints (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        url TEXT NOT NULL,
        method TEXT NOT NULL
          CHECK (method IN ('GET')),
        last_status TEXT
          CHECK (
            last_status IS NULL
            OR last_status IN (
              'operational',
              'slow',
              'down',
              'unknown'
            )
          ),
        last_latency_ms INTEGER
          CHECK (
            last_latency_ms IS NULL
            OR last_latency_ms >= 0
          ),
        last_status_code INTEGER,
        last_error TEXT,
        last_checked_at TEXT
      );

      CREATE TABLE IF NOT EXISTS health_checks (
        id INTEGER PRIMARY KEY,
        endpoint_id INTEGER,
        endpoint_name TEXT NOT NULL,
        endpoint_url TEXT NOT NULL,
        status TEXT NOT NULL
          CHECK (
            status IN (
              'operational',
              'slow',
              'down',
              'unknown'
            )
          ),
        latency_ms INTEGER NOT NULL
          CHECK (latency_ms >= 0),
        status_code INTEGER,
        error TEXT,
        checked_at TEXT NOT NULL,
        FOREIGN KEY (endpoint_id)
          REFERENCES endpoints (id)
          ON DELETE SET NULL
      );

      CREATE INDEX IF NOT EXISTS
        idx_health_checks_endpoint_checked_at
      ON health_checks (endpoint_id, checked_at);
      """
    )
