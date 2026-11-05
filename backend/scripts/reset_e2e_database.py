from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
DATABASE_PATH = BACKEND_DIR / "data" / "e2e-test.db"

DATABASE_FILES = (
  DATABASE_PATH,
  Path(f"{DATABASE_PATH}-wal"),
  Path(f"{DATABASE_PATH}-shm"),
)

def reset_e2e_database() -> None:
  if DATABASE_PATH.name != "e2e-test.db":
    raise RuntimeError("Unexpected database path.")
  for file_path in DATABASE_FILES:
    if file_path.exists():
      file_path.unlink()
      print(f"Removed: {file_path.name}")
    else:
      print(f"Not found: {file_path.name}")

  print("E2E database reset completed.")


if __name__ == "__main__":
  reset_e2e_database()
