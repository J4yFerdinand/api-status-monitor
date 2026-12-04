# Architecture Documentation

## 1. System Overview

API Status Monitor is a lightweight application designed to monitor the availability and response time of HTTP endpoints.

The application follows a simple client-server architecture composed of:

- **Frontend:** React and TypeScript application that provides the monitoring dashboard.
- **Backend:** FastAPI application responsible for endpoint management, health checks, monitoring, and metrics.
- **Database:** SQLite database used to persist endpoints and their health check history.
- **Monitoring Engine:** Background asynchronous task that periodically checks registered endpoints.
- **Web Server:** Nginx serves the compiled frontend in the Docker production-like environment.

The frontend communicates directly with the backend through its REST API.

The backend manages application operations, executes HTTP checks, stores monitoring results, and exposes operational metrics.

## 2. System Architecture

### 2.1 High-Level Architecture

The following diagram illustrates the main application components and their interactions.

```mermaid
flowchart TD
  User[User]
  Browser[Web Browser]
  Nginx[Nginx]
  Frontend[React Frontend]
  API[FastAPI Backend]
  Checker[HTTP Checker]
  Monitor[Background Monitor]
  Storage[Storage Layer]
  Database[(SQLite Database)]
  Metrics[Metrics Module]

  User --> Browser
  Browser -->|Requests frontend assets| Nginx
  Nginx -->|Serves compiled static assets| Browser
  Browser -->|Runs| Frontend
  Frontend -->|REST API requests| API

  API --> Checker
  API --> Storage
  API --> Metrics

  Monitor --> Checker
  Monitor --> Storage
  Monitor --> Metrics

  Storage --> Database
  API -->|GET /metrics| Metrics
```

### 2.2 Component Responsibilities

| Component | Responsibility |
|---|---|
| React Frontend | Displays endpoint status, response times, and historical statistics |
| Nginx | Serves the compiled frontend and handles SPA routing |
| FastAPI | Exposes the REST API and coordinates application operations |
| HTTP Checker | Executes asynchronous HTTP GET requests |
| Background Monitor | Periodically checks registered endpoints |
| Storage Layer | Handles endpoint persistence and health check history |
| SQLite | Stores endpoint information and historical results |
| Metrics Module | Maintains in-memory application metrics |

## 3. Frontend Architecture

### 3.1 Technology Stack

The frontend is built using:

- React
- TypeScript
- Vite
- Vitest
- React Testing Library
- Playwright

### 3.2 Application Structure

The frontend follows a compact component-based structure.

| File | Responsibility |
|---|---|
| `src/main.tsx` | Initializes React and mounts the application |
| `src/App.tsx` | Main dashboard component, application state, API communication, and UI rendering |
| `src/App.css` | Application-specific styles |
| `src/index.css` | Global styles |
| `src/types/endpoints.ts` | Endpoint-related TypeScript definitions |
| `src/types/health.ts` | Health status TypeScript definitions |
| `src/types/responseTimes.ts` | Response time statistics definitions |
| `src/App.test.tsx` | Main application component tests |
| `src/test/setup.ts` | Test environment configuration |

### 3.3 Application Entry Point

The `main.tsx` file initializes the React application using `createRoot`.

The root component is wrapped in `StrictMode` and renders the `App` component.

### 3.4 State Management and API Communication

The `App.tsx` component centralizes the frontend application state and API communication.

It manages:

- Registered endpoints
- Loading and backend availability states
- Current endpoint health statuses
- Manual health check operations
- Historical response time statistics
- Expanded endpoint details
- Request errors and loading indicators

The frontend communicates directly with the backend using HTTP requests.

The API base URL is configured through the `VITE_API_URL` environment variable, which is incorporated during the Vite production build.

The frontend does not use a separate state management library or dedicated API service layer.

## 4. Backend Architecture

### 4.1 Technology Stack

The backend is built using:

- Python 3.12+
- FastAPI
- SQLite
- HTTPX
- Pydantic Settings
- Uvicorn
- Pytest
- Ruff

### 4.2 Application Modules

The backend separates responsibilities into focused modules.

| Module | Responsibility |
|---|---|
| `main.py` | FastAPI application, REST endpoints, CORS, exception handling, and application lifecycle |
| `checker.py` | Executes asynchronous HTTP requests and measures response times |
| `status.py` | Classifies HTTP check results and builds normalized health results |
| `monitor.py` | Runs the periodic background monitoring loop |
| `storage.py` | Implements endpoint CRUD operations and health check history persistence |
| `database.py` | Manages SQLite connections, transactions, schema initialization, and database readiness checks |
| `settings.py` | Loads and validates application settings using Pydantic Settings |
| `config.py` | Defines monitoring interval configuration |
| `metrics.py` | Maintains and exposes application metrics |
| `logging_config.py` | Configures centralized application logging |

### 4.3 HTTP Health Check Engine

The `checker.py` module uses HTTPX's asynchronous client to execute HTTP GET requests.

Each check:

1. Records the start time using `time.perf_counter()`
2. Creates an asynchronous HTTP client.
3. Executes an HTTP GET request
4. Measures the elapsed time
5. Returns the HTTP status code, response time, and any captured error.

The request timeout is configured to five seconds.

The checker handles the following errors:

- Timeout
- Connection error
- Remote protocol error

The checker is responsible for obtaining the HTTP result. Status classification is handled separately by `status.py`.

### 4.4 Health Status Classification

The `status.py` module converts HTTP check results into normalized health information.

The application supports four endpoint states:

| Status | Condition |
|---|---|
| `operational` | HTTP 2xx response with latency below one second |
| `slow` | HTTP 2xx response with latency equal to or above one second |
| `down` | HTTP 4xx/5xx response or captured request error |
| `unknown` | Any result that does not match the other conditions |

The slow response threshold is defined by `SLOW_THRESHOLD`, currently set to one second.

The resulting health information includes:

- Health status
- Response latency in milliseconds
- HTTP status code
- Error information, when available

### 4.5 Background Monitoring

The `monitor.py` module implements the periodic monitoring engine.

The monitoring process:

1. Retrieves all registered endpoints
2. Checks each endpoint sequentially
3. Classifies the result
4. Updates application metrics
5. Updates the endpoint's latest health information
6. Appends a new record to the health check history
7. Waits for the configured polling interval
8. Repeats the cycle

The polling interval is defined in `config.py` and currently set to 30 seconds.

Monitoring runs as an asynchronous background task managed by the FastAPI application lifespan.

The monitoring task handles cancellation during application shutdown and resets its running metric when it exits.

### 4.6 REST API

The FastAPI application exposes endpoints for:

- Application health and readiness
- Application metrics
- Endpoint creation, retrieval, update, and deletion
- Manual health check records
- Uptime statistics
- Historical response time statistics

The interactive API documentation is available through Swagger UI at `/docs`, with ReDoc at `/redoc`.

## 5. Monitoring Workflow

The following diagram illustrates the background monitoring cycle.

```mermaid
flowchart TD
  Start([Monitor Starts])
  Retrieve[Retrieve Registered Endpoints]
  Check[Execute HTTP GET Request]
  Classify[Classify Health Result]
  Metrics[Update Application Metrics]
  Update[Update Latest Endpoint Health]
  History[Record Health Check History]
  Wait[Wait 30 Seconds]
  Cancel{Cancellation Requested?}
  Stop([Monitor Stops])

  Start --> Retrieve
  Retrieve --> Check
  Check --> Classify
  Classify --> Metrics
  Metrics --> Update
  Update --> History
  History --> Wait
  Wait --> Cancel

  Cancel -->|No| Retrieve
  Cancel -->|Yes| Stop
```

### 5.1 Manual Health Checks

In addition to automatic monitoring, the application supports manual health checks.

A manual check is initiated through:

`POST /endpoints/{endpoint_id}/check`

The backend executes the same HTTP checking and status classification logic used by the background monitor.

The resulting health information is stored and returned to the frontend.

## 6. Data Architecture

### 6.1 Database Technology

The application uses SQLite as its relational database.

SQLite provides lightweight, file-based persistence without requiring a separate server.

The database schema is initialized by `database.py`.

Database operations are managed through the `get_connection()` context manager, which handles:

- Connection creation
- Row mapping through `sqlite3.Row`
- Foreign key enforcement
- Transaction commits and rollbacks
- Connection closure

### 6.2 Database Schema

The application uses two primary tables:

#### Endpoints

Stores registered HTTP endpoints and their latest health information.

| Column | Description |
|---|---|
| `id` | Primary key |
| `name` | Endpoint display name |
| `url` | Endpoint URL |
| `method` | HTTP method |
| `last_status` | Latest health status |
| `last_latency_ms` | Latest response latency |
| `last_status_code` | Latest HTTP status code |
| `last_error` | Latest captured error |
| `last_checked_at` | Timestamp of the latest check |

#### Health Checks

Stores historical health check records.

| Column | Description |
|---|---|
| `id` | Primary key |
| `endpoint_id` | Foreign key referencing an endpoint |
| `endpoint_name` | Endpoint name snapshot |
| `endpoint_url` | Endpoint URL snapshot |
| `status` | Health status |
| `latency_ms` | Response latency |
| `status_code` | HTTP status code |
| `error` | Captured error, if any |
| `checked_at` | Check timestamp |

### 6.3 Entity Relationship Diagram

```mermaid
erDiagram
  ENDPOINTS o|--o{ HEALTH_CHECKS : references

  ENDPOINTS {
    INTEGER id PK
    TEXT name
    TEXT url
    TEXT method
    TEXT last_status
    INTEGER last_latency_ms
    INTEGER last_status_code
    TEXT last_error
    TEXT last_checked_at
  }

  HEALTH_CHECKS {
    INTEGER id PK
    INTEGER endpoint_id FK
    TEXT endpoint_name
    TEXT endpoint_url
    TEXT status
    INTEGER latency_ms
    INTEGER status_code
    TEXT error
    TEXT checked_at
  }
```

### 6.4 Historical Data Retention

Health check history is preserved independently of the current endpoint record.

When an endpoint is deleted, its associated historical records are retained.

The foreign key uses `ON DELETE SET NULL`, removing the endpoint reference while preserving the historical endpoint name and URL snapshots.

An index on `(endpoint_id, checked_at)` supports historical check queries.

### 6.5 Uptime and Response Time Calculations

The storage layer provides aggregated statistics based on historical health checks.

Uptime is calculated using successful and failed checks:

- `operational` and `slow` count as successful checks
- `down` counts as a failed check
- `unknown` checks are excluded from the uptime percentage

Response time statistics include average, minimum, and maximum latency, together with historical response time records.

Unknown results are excluded from response time calculations.

## 7. Docker Architecture

### 7.1 Containerization

The application uses Docker Compose to orchestrate two services:

- `backend`: FastAPI application running on Uvicorn
- `frontend`: React production build served by Nginx

### 7.2 Docker Deployment Diagram

```mermaid
flowchart TD
  Browser[Web Browser]

  subgraph DockerHost[Docker Host]
    subgraph FrontendContainer[Frontend Container]
      Nginx[Nginx Server]
      Static[React Static Files]
      Nginx --> Static
    end

    subgraph BackendContainer[Backend Container]
      Uvicorn[Uvicorn]
      FastAPI[FastAPI Application]
      Uvicorn --> FastAPI
    end

    Volume[(api_status_data Volume)]
    Database[(SQLite Database)]
    
    FastAPI --> Database
    Database --- Volume
  end

  Browser -->|Port 80| Nginx
  Browser -->|Port 8001| Uvicorn
```

### 7.3 Frontend Container

The frontend Dockerfile uses a multi-stage build:

1. Node.js 24 Alpine builds the React application.
2. Nginx Alpine serves the generated static files.

The frontend container exposes port 80.

Nginx also provides SPA routing through a fallback to `index.html`.

Static assets under `/assets/` receive long-lived immutable cache headers.

### 7.4 Backend Container

The backend container uses Python 3.12 Slim.

The application runs through Uvicorn and listens on port 8000 inside the container.

The backend container exposes its application through the host port 8001.

### 7.5 Networking and Ports

Docker Compose publishes the services using the following mappings:

| Service | Host Port | Container Port |
|---|---:|---:|
| Frontend | 80 | 80 |
| Backend | 8001 | 8000 |

Both host ports are bound to `127.0.0.1`.

The frontend communicates directly with the backend through `http://localhost:8001`.

The backend allows the frontend origin through its CORS configuration.

### 7.6 Persistent Storage

Docker Compose defines a named volume:

`api_status_data`

The volume is mounted at `/app/data` inside the backend container.

The SQLite database is stored at:

`/app/data/api_status_monitor.db`

The named volume preserves database contents across container restarts and recreation, provided the volume is not explicitly removed.

## 8. Configuration and Observability

### 8.1 Environment Configuration

The backend uses Pydantic Settings to load configuration from environment variables and an optional `.env` file.

The supported settings include:

| Variable | Default |
|---|---|
| `API_STATUS_MONITOR_DB_PATH` | `backend/data/api_status_monitor.db` |
| `API_STATUS_MONITOR_DISABLE_MONITOR` | `false` |
| `API_STATUS_MONITOR_CORS_ORIGINS` | `["http://localhost:5173"]` |

Docker Compose overrides the database path and CORS origins for the containerized environment.

The frontend uses the `VITE_API_URL` build argument to configure the backend API URL.

### 8.2 Logging

Application logging is configured centrally through `logging_config.py`.

The logging configuration uses:

- INFO as the default logging level.
- Timestamp.
- Severity level.
- Logger name.
- Log message.

The monitoring engine logs startup, endpoint failures, cancellation events, and unexpected exceptions. Routine check results and polling details are logged at DEBUG level.

### 8.3 Health and Readiness Checks

The backend exposes two health-related endpoints:

**`GET /health`**

Provides a basic liveness check indicating that the application is responding.

**`GET /health/ready`**

Checks whether the SQLite database is accessible.

The readiness endpoint returns HTTP 503 when the database is unavailable.

### 8.4 Application Metrics

The `/metrics` endpoint exposes application metrics in Prometheus text exposition format.

The metrics module tracks:

| Metric | Description |
|---|---|
| `checks_total` | Total number of HTTP checks |
| `checks_successful_total` | Successful checks |
| `checks_failed_total` | Failed checks |
| `checks_unknown_total` | Checks with unknown status |
| `check_duration_seconds_sum` | Accumulated check duration |
| `check_duration_seconds_count` | Number of completed checks |
| `monitor_running` | Indicates whether the monitoring loop is running |

Metrics are maintained in memory and are reset when the backend process restarts.

They are independent of the historical health check records persisted in SQLite.

## 9. Architectural Characteristics and Constraints

The current architecture intentionally favors simplicity and minimal operational complexity.

Key characteristics include:

- SQLite is used instead of an external database server.
- The backend uses a single Uvicorn worker.
- Background monitoring runs within the FastAPI application lifecycle.
- Endpoint checks are executed sequentially within each monitoring cycle.
- Application metrics are stored in memory.
- Historical health check records are persisted in SQLite.
- The frontend and backend communicate directly through HTTP.
- Docker Compose provides the local production-like deployment environment.

The initial deployment to an external hosting provider remains pending due to the requirement for free hosting, registration without a payment card, and persistent storage compatible with SQLite.

The current implementation therefore prioritizes preserving the existing architecture rather than introducing additional infrastructure or database dependencies.
