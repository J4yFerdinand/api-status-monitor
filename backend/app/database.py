import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Iterator  # noqa: UP035

from app.settings import settings


@contextmanager
def get_connection(
  database_path: str | Path | None = None,
) -> Iterator[sqlite3.Connection]:
  path = str(
    settings.database_path
    if database_path is None
    else database_path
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

def check_database_connection(
  database_path: str | Path | None = None,
) -> bool:
  path = Path(
    settings.database_path
    if database_path is None
    else database_path
  ).resolve()

  if not path.is_file():
    return False
  
  try:
    with closing(
      sqlite3.connect(
        f"{path.as_uri()}?mode=ro",
        uri=True,
      )
    ) as connection:
      connection.execute("SELECT 1")
    return True
  except sqlite3.Error:
    return False
