# Technical Decisions

## 1. Introduction

This document records the main technical and architectural decisions made during the development of API Status Monitor.

Each decision describes its context, the selected approach, the rationale behind it, and its technical consequences.

The purpose is to preserve the reasoning behind the current implementation and provide context for future maintenance and development.

## 2. Frontend Technology Decisions

### 2.1 React, TypeScript, and Vite

**Context:**

The application requires a responsive dashboard capable of displaying endpoint status information, monitoring results, and historical statistics.

**Decision:**

Use React, TypeScript, and Vite as the frontend technology stack.

**Rationale:**

- React provides a component-based architecture suitable for building interactive user interfaces.
- TypeScript introduces static typing, improving code maintainability and reducing common development errors.
- Vite provides a lightweight development environment and an optimized production build process.

**Consequences:**

- Frontend development follows a component-based structure.
- TypeScript requires explicit type definitions for application data and API responses.
- Vite handles development and production asset generation.

## 3. Backend Technology Decisions

### 3.1 Python and FastAPI

**Context:**

The application requires an HTTP API capable of managing endpoints, executing health checks, storing monitoring results, and exposing application diagnostics.

**Decision:**

Use Python with FastAPI for the backend implementation.

**Rationale:**

- Python provides a straightforward development experience and a mature ecosystem.
- FastAPI supports asynchronous request handling and automatic API documentation.
- Pydantic provides data validation and settings management.
- FastAPI's application lifespan mechanism provides a suitable place to manage the background monitoring process.

**Consequences:**

- Backend functionality is organized into dedicated application modules.
- API request and response data is validated through Pydantic.
- Interactive API documentation is available through Swagger UI and ReDoc.

## 4. Database and Persistence Decisions

### 4.1 SQLite as the Database

**Context:**

The application needs persistent storage for registered endpoints, health check results, and historical monitoring data.

The initial deployment target also prioritizes a zero recurring cost.

**Decision:**

Use SQLite as the application's relational database.

**Rationale:**

- SQLite does not require a separate database server.
- It provides persistent relational storage with minimal infrastructure overhead.
- It is suitable for the application's current scope and expected initial deployment model.
- It avoids introducing additional infrastructure and recurring hosting costs.

**Consequences:**

- Database storage is managed through a local SQLite database file.
- Docker deployments use a persistent volume to preserve database data.
- Database concurrency and write throughput remain subject to SQLite's limitations.
- A database migration may be considered if future scalability or deployment requirements justify it.

### 4.2 Direct SQL Instead of an ORM

**Context:**

The application's data model is relatively small and consists of a limited number of related entities.

**Decision:**

Use Python's built-in SQLite support and direct SQL queries instead of introducing an Object-Relational Mapping (ORM) library.

**Rationale:**

- The current data model does not require the additional abstraction of an ORM.
- Direct SQL keeps database operations explicit.
- Python's standard library provides the required SQLite functionality without an additional runtime dependency.

**Consequences:**

- Database queries and persistence operations are managed explicitly.
- SQL statements remain part of the backend implementation.
- Future changes to the data model may require additional manual query and schema updates.

## 5. Monitoring Architecture Decisions

### 5.1 Asynchronous Background Monitoring

**Context:**

The application must periodically check registered endpoints without requiring users to initiate every health check manually.

**Decision:**

Implement a background monitoring process integrated into FastAPI's application lifespan.

**Rationale:**

- The monitoring process starts and stops with the application lifecycle.
- Asynchronous HTTP requests allow the application to perform health checks without blocking the event loop while waiting for network responses.
- A configurable monitoring interval provides control over the frequency of automated checks.

**Consequences:**

- The monitoring process runs within the backend application.
- Automated checks are executed sequentially.
- Monitoring activity is managed through an asynchronous task.
- The current implementation is designed for a single backend worker rather than a distributed monitoring environment.

### 5.2 In-Memory Application Metrics

**Context:**

The application needs basic operational metrics to expose monitoring activity and check results.

**Decision:**

Keep application metrics in memory and expose them through a Prometheus-compatible `/metrics` endpoint.

**Rationale:**

- The current metrics requirements are limited and do not justify additional infrastructure.
- In-memory counters avoid unnecessary database writes.
- A text-based metrics endpoint provides compatibility with Prometheus-style monitoring systems.

**Consequences:**

- Application metrics are reset when the backend process restarts.
- Historical health check records remain persisted in SQLite.
- The metrics endpoint provides operational counters and duration measurements, not a persistent historical metrics database.

## 6. Deployment Decisions

### 6.1 Docker and Docker Compose

**Context:**

The application contains separate frontend and backend services, together with persistent database storage.

A consistent environment is needed for local production-like execution.

**Decision:**

Use Docker and Docker Compose to build and run the application services.

**Rationale:**

- Docker provides isolated and reproducible service environments.
- Docker Compose simplifies multi-container configuration and startup.
- Separate frontend and backend images preserve the application's service boundaries.
- Docker volumes provide persistent storage for SQLite data.

**Consequences:**

- The application can be started using Docker Compose.
- Frontend and backend services run in separate containers.
- Database files are stored in a persistent Docker volume.
- The current configuration is intended for a single-host deployment.

### 6.2 Nginx and Uvicorn

**Context:**

The frontend requires a production web server for static assets, while the backend requires an ASGI server to run FastAPI.

**Decision:**

Use Nginx to serve the frontend production build and Uvicorn to run the FastAPI backend.

**Rationale:**

- Nginx is suitable for serving static frontend assets.
- Uvicorn provides the ASGI server required by FastAPI.
- Both services can run independently in their respective containers.

**Consequences:**

- The frontend is built into static files and served by Nginx.
- The backend is served by Uvicorn.
- The browser communicates directly with the backend API using the configured API URL.
- The current backend configuration uses a single Uvicorn worker.

## 7. Operational Constraints

### 7.1 Zero-Cost Deployment Requirement

**Context:**

The initial deployment strategy prioritizes a recurring infrastructure cost of zero and does not assume access to a credit or debit card for provider verification.

**Decision:**

Preserve the existing Docker-based architecture and SQLite persistence while postponing external deployment until a compatible hosting provider is available.

**Rationale:**

- The evaluated hosting options did not satisfy all registration, pricing, and persistence requirements.
- Using temporary storage would compromise the application's persistent monitoring history.
- Migrating the database or changing essential components solely to accommodate an unsuitable hosting provider would introduce unnecessary scope.

**Consequences:**

- External deployment remains pending.
- Local Docker-based execution remains available.
- SQLite remains the selected database for the current version.
- Alternative hosting providers may be evaluated when their requirements can be verified.
- Database migration and architectural changes remain potential considerations for a future version rather than requirements of the current implementation.

## 8. Summary

The current architecture prioritizes simplicity, maintainability, low infrastructure overhead, and persistent monitoring data.

The selected technologies provide the functionality required by the current application without introducing unnecessary services or dependencies.

Future changes should be driven by concrete scalability, operational, or product requirements rather than by introducing additional complexity prematurely.
