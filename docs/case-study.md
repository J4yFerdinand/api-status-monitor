# API Status Monitor

**A Full-Stack Application for HTTP API Monitoring.**

## Project Overview

API Status Monitor is a full-stack web application designed to monitor the availability and response times of HTTP APIs.

The application allows users to register API endpoints, perform manual and automated health checks, monitor current availability, and review historical performance data through a centralized dashboard.

The project was built to demonstrate practical full-stack development skills, including frontend development, backend API design, database persistence, automated testing, containerization, and application observability.

## The Problem

When managing multiple HTTP APIs, keeping track of their availability and response times can become difficult without a centralized monitoring solution.

Developers need a straightforward way to:

- Monitor multiple API endpoints.
- Identify unavailable or slow services.
- Review historical health check results.
- Understand API response-time trends.
- Diagnose monitoring and application errors.

API Status Monitor addresses these needs through a lightweight monitoring application with persistent historical data.

## The Solution

I developed a client-server application with a React and TypeScript frontend and a Python FastAPI backend.

The backend performs HTTP health checks, classifies endpoint availability, records monitoring results in SQLite, and exposes REST API endpoints for the frontend.

The dashboard provides a centralized view of monitored services, their current status, response times, and historical performance statistics.

## Key Features

### Endpoint Management

- Register HTTP API endpoints.
- View and manage registered endpoints.
- Update endpoint information.
- Remove endpoints when they are no longer needed.

### Automated Monitoring

- Perform manual health checks.
- Execute periodic background health checks.
- Classify endpoint states as operational, slow, down, or unknown.
- Measure HTTP response times.

### Historical Monitoring Data

- Persist health check results in SQLite.
- Review historical monitoring records.
- Calculate endpoint uptime statistics.
- Display average, minimum, and maximum response times.

### Application Observability

- Centralized application logging.
- Liveness and database readiness diagnostics.
- Application metrics exposed in Prometheus-compatible text format.
- Monitoring activity and check-duration measurements.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| Database | SQLite |
| HTTP Client | HTTPX |
| Containerization | Docker, Docker Compose |
| Web Server | Nginx |
| Backend Testing | Pytest |
| Frontend Testing | Vitest, React Testing Library |
| End-to-End Testing | Playwright |
| Code Quality | Ruff, ESLint, TypeScript |

## Architecture

The application follows a client-server architecture with three main components:

1. **Frontend:** React application responsible for the dashboard and user interactions.
2. **Backend:** FastAPI application responsible for endpoint management, health checks, monitoring, and data access.
3. **Database:** SQLite database responsible for persistent endpoint and monitoring history storage.

### System Architecture

```mermaid
flowchart TD
  A[User / Browser]
  B[Nginx Static Web Server]
  C[React Application]
  D[FastAPI Backend]
  E[(SQLite Database)]

  A -->|Requests frontend assets| B
  B -->|Serves compiled frontend| A
  A -->|Runs| C
  C -->|Direct REST API Requests| D
  D --> E
```

### Monitoring Workflow

```mermaid
flowchart TD
  A[Manual Check or Background Monitor]
  B[HTTP Health Check]
  C[Measure Response Time]
  D[Classify Endpoint Status]
  E[Store Monitoring Result]
  F[Expose Data Through REST API]
  G[Update Dashboard]

  A --> B
  B --> C
  C --> D
  D --> E
  E --> F
  F --> G
```

For a more detailed explanation, see [Architecture Documentation](architecture.md).

## Engineering Decisions

Several technical decisions shaped the implementation:

- **SQLite:** Selected as a lightweight relational database that provides persistent storage without requiring a separate database server.
- **Direct SQL:** Used Python's built-in SQLite support instead of introducing an ORM dependency.
- **FastAPI Lifespan:** Background monitoring is managed through the application's lifecycle.
- **Docker Compose:** Used to orchestrate the frontend and backend services.
- **Persistent Docker Volume:** Ensures SQLite data survives container restarts and recreations.
- **In-Memory Application Metrics:** Keeps operational counters lightweight while historical monitoring records remain persisted in SQLite.

Additional decisions and their rationale are documented in [Technical Decisions](decisions.md).

## Testing and Quality Assurance

The application includes automated testing across backend, frontend, and end-to-end workflows.

| Test Suite | Results |
|---|---:|
| Backend — Pytest | 71 passed |
| Frontend — Vitest | 3 passed |
| End-to-End — Playwright | 11 passed |
| **Total Automated Tests** | **85 passed** |

Additional quality checks were completed successfully:

- Ruff static code analysis.
- ESLint code quality checks.
- TypeScript compilation.
- Vite production build.

## Docker Environment and Deployment Status

The application was successfully containerized using Docker Compose.

The local production-like environment includes:

- Nginx serving the compiled React frontend.
- FastAPI running through Uvicorn.
- SQLite using a persistent Docker volume.

The containerized environment was tested locally, including application startup, API communication, and database persistence across container restarts.

**External production deployment is currently pending.**

The initial deployment requires a hosting provider that satisfies three constraints:

- Zero recurring infrastructure cost.
- Registration without mandatory credit or debit card verification.
- Persistent storage compatible with the existing SQLite architecture.

The current architecture and database selection are intentionally preserved until a suitable provider becomes available.

## Screenshots

### Application Dashboard

![API Status Monitor Dashboard](screenshots/dashboard.png)

### Historical Response-Time Statistics

![Historical Response Times](screenshots/response-times.png)

## Project Outcome

API Status Monitor demonstrates the development of a complete full-stack application, from frontend implementation and backend API design to persistent storage, automated testing, containerization, and observability.

The project also demonstrates practical engineering decisions around application architecture, database selection, testing strategy, and deployment constraints.

**Project Status:** Core application completed, locally validated, and documented. External deployment pending.
