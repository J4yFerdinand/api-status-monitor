import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel, HttpUrl

from app.checker import check_url
from app.database import check_database_connection
from app.logging_config import configure_logging
from app.metrics import record_check, render_metrics
from app.monitor import monitor
from app.settings import settings
from app.status import build_health_result
from app.storage import (
  create_endpoint,  # POST /endpoints
  delete_endpoint,  # DELETE /endpoints/{endpoint_id}
  get_endpoint,  # GET /endpoints/{endpoint_id}
  get_endpoint_response_times,  # GET /endpoints/{endpoint_id}/response-times
  get_endpoint_uptime,  # GET /endpoints/{endpoint_id}/uptime
  list_endpoints,  # GET /endpoints/{endpoint_id}
  list_health_checks,  # GET /endpoints/{endpoint_id}/history
  record_health_check,  # POST /endpoints/{endpoint_id}/check
  update_endpoint,  # PATCH /endpoints/{endpoint_id}
  update_endpoint_health,  # POST /endpoints/{endpoint_id}/check
)

configure_logging()

logger = logging.getLogger(__name__)

class EndpointCreate(BaseModel):
  name: str
  url: HttpUrl
  method: Literal["GET"]


class EndpointUpdate(BaseModel):
  name: str | None = None
  url: HttpUrl | None = None
  method: Literal["GET"] | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
  logger.info("Application started")

  monitor_task = None

  if not settings.disable_monitor:
    monitor_task = asyncio.create_task(monitor())

  try:
    yield
  finally:
    if monitor_task is not None:
      monitor_task.cancel()

      try:
        await monitor_task
      except asyncio.CancelledError:
        pass


app = FastAPI(lifespan=lifespan)

app.add_middleware(
  CORSMiddleware,
  allow_origins=settings.cors_origins,
  allow_credentials=True,
  allow_methods=["*"],
  allow_headers=["*"],
)


@app.exception_handler(HTTPException)
async def http_exception_handler(
  request: Request,
  exc: HTTPException,
):
  if isinstance(exc.detail, dict):
    error = exc.detail
  else:
    error = {
      "code": "HTTP_ERROR",
      "message": str(exc.detail),
    }

  return JSONResponse(
    status_code=exc.status_code,
    content={
      "error": error,
    }
  )


@app.get("/health")
async def health_check():
  return {"status": "ok"}


@app.get("/health/ready")
async def readiness_check():
  if not check_database_connection():
    return JSONResponse(
      status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
      content={
        "status": "error",
        "database": "unavailable",
      },
    )
  return {
    "status": "ok",
    "database": "ok",
  }

@app.get("/metrics", response_class=PlainTextResponse)
async def metrics():
  return PlainTextResponse(
    content=render_metrics(),
    media_type="text/plain; version=0.0.4; charset=utf-8",
  )

#* Create endpoints
@app.post(
  "/endpoints",
  status_code=status.HTTP_201_CREATED,
)
async def create_endpoint_route(endpoint: EndpointCreate):
  return create_endpoint(endpoint.model_dump())


#* List endpoints
@app.get("/endpoints")
async def list_endpoints_route():
  return list_endpoints()


#* Get an endpoint
@app.get("/endpoints/{endpoint_id}")
async def get_endpoint_route(endpoint_id: int):
  endpoint = get_endpoint(endpoint_id)

  if endpoint is None:
    raise HTTPException(
      status_code=404,
      detail={
        "code": "ENDPOINT_NOT_FOUND",
        "message": "Endpoint not found",
      },
    )

  return endpoint


#* Get endpoint health history
@app.get("/endpoints/{endpoint_id}/history")
async def get_endpoint_history_route(
  endpoint_id: int,
  limit: int = Query(default=100, ge=1, le=500),
):
  endpoint = get_endpoint(endpoint_id)

  if endpoint is None:
    raise HTTPException(
      status_code=404,
      detail={
        "code": "ENDPOINT_NOT_FOUND",
        "message": "Endpoint not found",
      },
    )

  return list_health_checks(
    endpoint_id,
    limit=limit,
  )


#* Get endpoint uptime metrics
@app.get("/endpoints/{endpoint_id}/uptime")
async def get_endpoint_uptime_route(endpoint_id: int):
  uptime = get_endpoint_uptime(endpoint_id)

  if uptime is None:
    raise HTTPException(
      status_code=404,
      detail={
        "code": "ENDPOINT_NOT_FOUND",
        "message": "Endpoint not found",
      },
    )

  return uptime


#* Get endpoint response-time metrics
@app.get("/endpoints/{endpoint_id}/response-times")
async def get_endpoint_response_times_route(endpoint_id: int):
  response_times = get_endpoint_response_times(endpoint_id)

  if response_times is None:
    raise HTTPException(
      status_code=404,
      detail={
        "code": "ENDPOINT_NOT_FOUND",
        "message": "Endpoint not found",
      },
    )

  return response_times


#* Update an endpoint
@app.patch("/endpoints/{endpoint_id}")
async def update_endpoint_route(
  endpoint_id: int,
  endpoint_update: EndpointUpdate,
):
  updates = endpoint_update.model_dump(exclude_unset=True)

  if not updates:
    raise HTTPException(
      status_code=400,
      detail={
        "code": "NO_FIELDS_TO_UPDATE",
        "message": "No fields to update"
      },
    )

  endpoint = update_endpoint(endpoint_id, updates)

  if endpoint is None:
    raise HTTPException(
      status_code=404,
      detail={
        "code": "ENDPOINT_NOT_FOUND",
        "message": "Endpoint not found",
      },
    )

  return endpoint


#* Delete an endpoint
@app.delete(
  "/endpoints/{endpoint_id}",
  status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_endpoint_route(endpoint_id: int):
  deleted = delete_endpoint(endpoint_id)

  if not deleted:
    raise HTTPException(
      status_code=404,
      detail={
        "code": "ENDPOINT_NOT_FOUND",
        "message": "Endpoint not found",
      },
    )


#* Health Checker
@app.post("/endpoints/{endpoint_id}/check")
async def check_endpoint(endpoint_id: int):
  endpoint = get_endpoint(endpoint_id)

  if endpoint is None:
    raise HTTPException(
      status_code=404,
      detail={
        "code": "ENDPOINT_NOT_FOUND",
        "message": "Endpoint not found",
      },
    )

  result = await check_url(str(endpoint["url"]))
  health_result = build_health_result(result)

  record_check(
    status=health_result["status"],
    duration=result["response_time"],
  )

  update_endpoint_health(
    endpoint_id,
    health_result,
  )

  record_health_check(
    endpoint_id,
    health_result,
  )

  return health_result
