# API Status Monitor

## Overview

API Status Monitor is a lightweight application for monitoring the availability and response times of HTTP APIs.

It allows users to register and manage API endpoints, perform manual and automated health checks, and review historical monitoring data through a centralized dashboard.

The application provides endpoint status information, response time tracking, uptime metrics, and basic operational observability.

For a detailed overview of the problem, solution, architecture, engineering decisions, and testing approach, see the [Project Case Study](docs/case-study.md).

## Features

- **Endpoint Management:** Register, update, and delete API endpoints.
- **Manual Health Checks:** Trigger on-demand HTTP availability checks.
- **Automated Monitoring:** Periodically check registered endpoints in the background.
- **Response Time Monitoring:** Measure and track HTTP response times.
- **Health Check History:** Store and retrieve historical health check results.
- **Uptime Metrics:** Track endpoint availability over time.
- **Historical Response Time Metrics:** Review response time trends.
- **Operational Observability:** Centralized logging, health diagnostics, and application metrics.
- **Persistent Storage:** Store monitoring data in a SQLite database.
- **Endpoint Status Classification:** Classify endpoint health as operational, slow, down, or unknown.

## Screenshots

### Dashboard

The dashboard displays monitored endpoints, their current availability status, HTTP response codes, and response times.

![API Status Monitor Dashboard](docs/screenshots/dashboard.png)

### Historical Response Times

The historical statistics view displays average, minimum, and maximum response latency, along with the number of valid measurements.

![Historical Response Times](docs/screenshots/response-times.png)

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

## Architecture Overview

API Status Monitor follows a simple client-server architecture composed of a React frontend, a FastAPI backend, and a SQLite database.

### Application Components

- **Frontend:** A React application built with TypeScript and Vite, providing the user interface for endpoint management and monitoring results.
- **Web Server:** Nginx serves the compiled frontend application in the Docker production-like environment.
- **Backend:** A FastAPI application exposes the REST API, performs HTTP health checks, manages monitoring tasks, and handles application logic.
- **Database:** SQLite stores registered endpoints and historical health check results.

### Application Flow

1. The browser requests the compiled frontend assets from Nginx.
2. Nginx serves the static React application to the browser.
3. The React application communicates directly with the FastAPI backend through HTTP requests.
4. The backend processes API requests, performs health checks, and stores monitoring results in SQLite.
5. The frontend retrieves and displays endpoint status and historical monitoring information.

### Docker Environment

Docker Compose orchestrates the frontend and backend services.

- The frontend container builds the React application and serves its static files through Nginx.
- The backend container runs the FastAPI application using Uvicorn.
- A named Docker volume (`api_status_data`) persists the SQLite database across container restarts and recreations.

The application uses separate frontend and backend services while keeping database storage local to the backend container through a persistent volume.

## Project Structure

```text
api-status-monitor/
├── backend/
│   ├── app/
│   │   ├── checker.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── logging_config.py
│   │   ├── main.py
│   │   ├── metrics.py
│   │   ├── monitor.py
│   │   ├── settings.py
│   │   ├── status.py
│   │   └── storage.py
│   ├── data/
│   ├── scripts/
│   ├── tests/
│   ├── .dockerignore
│   ├── .env.example
│   ├── Dockerfile
│   └── pyproject.toml
├── docs/
│   ├── architecture.md
│   ├── case-study.md
│   ├── decisions.md
│   └── screenshots/
│       ├── dashboard.png
│       └── response-times.png
├── frontend/
│   ├── e2e/
│   ├── src/
│   ├── public/
│   ├── .dockerignore
│   ├── .env.example
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   ├── package-lock.json
│   ├── playwright.config.ts
│   └── vite.config.ts
├── compose.yaml
└── README.md
```

- `backend/data/` stores the local SQLite database and is generated automatically when the database is initialized.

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
| `API_STATUS_MONITOR_DB_PATH` | SQLite database file path | `backend/data/api_status_monitor.db` |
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

## Docker Production-like Environment

Build and start the application:

```bash
docker compose up --build -d
```

The application will be available at:

- Frontend: `http://localhost`
- Backend: `http://127.0.0.1:8001`

Docker Compose provides the environment variables required by each service.

SQLite data is persisted through the `api_status_data` Docker volume.

Stop the application:

```bash
docker compose down
```

The persistent database volume is retained when using this command.

## API Documentation

The backend exposes a REST API for endpoint management, health monitoring, historical data retrieval, and operational diagnostics.

### Base URL

- Local development: `http://127.0.0.1:8000`
- Docker environment: `http://127.0.0.1:8001`

### Health & Observability

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Checks whether the application is running. |
| `GET` | `/health/ready` | Checks application readiness and database connectivity. |
| `GET` | `/metrics` | Exposes application metrics in Prometheus text format. |

### Endpoint Management

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/endpoints` | Registers a new API endpoint. |
| `GET` | `/endpoints` | Retrieves all registered endpoints. |
| `GET` | `/endpoints/{endpoint_id}` | Retrieves a specific endpoint. |
| `PATCH` | `/endpoints/{endpoint_id}` | Updates an existing endpoint. |
| `DELETE` | `/endpoints/{endpoint_id}` | Deletes an endpoint. |

### Monitoring Data

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/endpoints/{endpoint_id}/history` | Retrieves historical health check results. |
| `GET` | `/endpoints/{endpoint_id}/uptime` | Retrieves endpoint uptime metrics. |
| `GET` | `/endpoints/{endpoint_id}/response-times` | Retrieves historical response-time metrics. |

The history endpoint accepts an optional `limit` query parameter. Its default value is `100`, with a minimum of `1` and a maximum of `500`.

### Manual Health Checks

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/endpoints/{endpoint_id}/check` | Triggers an on-demand health check for a registered endpoint and records the result. |

### API Responses

The API uses standard HTTP status codes to communicate request results.

Some relevant examples include:

- `200 OK`: Successful retrieval or operation.
- `201 Created`: Endpoint successfully registered.
- `204 No Content`: Endpoint successfully deleted.
- `400 Bad Request`: Invalid update request, such as an empty update.
- `404 Not Found`: Requested endpoint does not exist.
- `503 Service Unavailable`: Readiness check failed because the database is unavailable.

### Interactive API Documentation

FastAPI automatically generates interactive API documentation based on the application's OpenAPI specification.

When the backend is running, the documentation is available at:

- **Swagger UI:** `/docs`
- **ReDoc:** `/redoc`
- **OpenAPI specification:** `/openapi.json`

These endpoints allow developers to explore the available API operations, inspect request and response schemas, and interact with the API.

## Deployment Status

The initial production deployment (Milestone 33) is currently paused.

### Current Status

- Production build and Docker configuration completed.
- Local production-like execution validated with Docker Compose.
- SQLite persistence verified through a Docker volume.
- Cloud provider evaluation completed, but no suitable free hosting option has been confirmed.

### Deployment Constraints

The deployment must meet the following requirements:

- $0 recurring cost.
- No credit or debit card required for registration.
- Support for the existing Docker-based architecture.
- Persistent storage compatible with SQLite.
- No mandatory paid upgrades or commitments.

Oracle Cloud Infrastructure Always Free was initially selected, but account registration requires a credit or debit card for verification. This prevents proceeding with the setup.

Hugging Face Spaces was also evaluated but does not meet the current requirements for free persistent Docker hosting.

### Current Decision

The project will retain its existing architecture:

- FastAPI backend.
- React frontend served through Nginx.
- SQLite database.
- Docker Compose for container orchestration.

No database migration or essential architectural changes will be introduced solely to enable deployment.

Milestone 33 will remain paused until a hosting provider that satisfies all deployment requirements becomes available.

Deployment activities will resume once a suitable provider is identified and verified.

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
