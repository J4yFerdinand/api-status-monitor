# API Status Monitor

A lightweight application for monitoring the availability and response time of HTTP APIs.

## Tech Stack

### Frontend
- React
- TypeScript
- Vite

### Backend
- Python 3.12+
- FastAPI
- SQLite
- Pydantic Settings

### Development & Testing
- Vitest
- React Testing Library
- Playwright
- Pytest
- Ruff

### Infrastructure
- Docker
- Docker Compose

## Project Structure

```text
api-status-monitor/
├── backend/
│   ├── app/
│   ├── data/
│   ├── scripts/
│   ├── tests/
│   ├── .env.example
│   ├── Dockerfile
│   └── pyproject.toml
├── frontend/
│   ├── e2e/
│   ├── src/
│   ├── .env.example
│   ├── Dockerfile
│   └── package.json
├── compose.yaml
└── README.md
```

- `backend/data/` is generated automatically when the local database is initialized.

## Prerequisites

- Python 3.12 or higher
- Node.js 24
- npm
- Git
- Docker and Docker Compose (for containerized execution)

## Environment Configuration

The application uses environment variables to configure the backend and frontend.

### Backend

| Variable | Description | Default |
|---|---|---|
| `API_STATUS_MONITOR_DB_PATH` | SQLite database path | `backend/data/api_status_monitor.db` |
| `API_STATUS_MONITOR_DISABLE_MONITOR` | Disables the background monitoring task | `false` |
| `API_STATUS_MONITOR_CORS_ORIGINS` | Allowed CORS origins | `["http://localhost:5173"]` |

Backend configuration is managed through Pydantic Settings.

An optional `.env` file can be created from the provided template:

```bash
cd backend
cp .env.example .env
```

### Frontend

| Variable | Description | Default |
|---|---|---|
| `VITE_API_URL` | Backend API URL | `http://127.0.0.1:8000` |

Create the local environment file:

```bash
cd frontend
cp .env.example .env
```

Environment files containing local configuration should not be committed to Git.

## Local Development

### Backend

Navigate to the backend directory:

```bash
cd backend
```

Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/Scripts/activate
```

Install the project and development dependencies:

```bash
python -m pip install -e . --group dev
```

Start the development server:

```bash
uvicorn app.main:app --reload
```

Backend URL:

`http://127.0.0.1:8000`

### Frontend

Navigate to the frontend directory:

```bash
cd frontend
```

Install dependencies:

```bash
npm ci
```

Start the development server:

```bash
npm run dev
```

Frontend URL:

`http://localhost:5173`

## Docker Development

Build and start the application:

```bash
docker compose up --build -d
```

The application will be available at:

- Frontend: `http://localhost:5173`
- Backend: `http://127.0.0.1:8001`

Docker Compose provides the environment variables required by each service.

SQLite data is persisted through the `api_status_data` Docker volume.

Stop the application:

```bash
docker compose down
```

The persistent database volume is retained when using this command.

## Testing & Quality

### Backend

Run the following commands from the `backend/` directory:

Run unit and integration tests:

```bash
pytest
```

Run Ruff:

```bash
ruff check .
```

### Frontend

Run the following commands from the `frontend/` directory:

Run unit tests:

```bash
npm test
```

Run end-to-end tests:

```bash
npm run test:e2e
```

Run ESLint:

```bash
npm run lint
```

Build the frontend:

```bash
npm run build
```
