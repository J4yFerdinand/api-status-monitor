from pathlib import Path  # noqa: I001

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


DEFAULT_DATABASE_PATH = (
  Path(__file__).resolve().parent.parent
  / "data"
  / "api_status_monitor.db"
)

class Settings(BaseSettings):
  database_path: Path = Field(
    default=DEFAULT_DATABASE_PATH,
    validation_alias="API_STATUS_MONITOR_DB_PATH",
  )
  disable_monitor: bool = False
  cors_origins: list[str] = ["http://localhost:5173"]

  model_config = SettingsConfigDict(
    env_file=".env",
    env_file_encoding="utf-8",
    env_prefix="API_STATUS_MONITOR_",
    extra="ignore",
  )

settings = Settings()
