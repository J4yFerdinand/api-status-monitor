from typing import Literal

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, HttpUrl

from app.checker import check_url
from app.status import build_health_result


class EndpointCreate(BaseModel):
  name: str
  url: HttpUrl
  method: Literal["GET"]

class EndpointUpdate(BaseModel):
  name: str | None = None
  url: HttpUrl | None = None
  method: Literal["GET"] | None = None

app = FastAPI()

app.add_middleware(
  CORSMiddleware,
  allow_origins=["http://localhost:5173"],
  allow_credentials=True,
  allow_methods=["*"],
  allow_headers=["*"]
)

endpoints = {}
next_endpoint_id = 1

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

#* Create endpoints
@app.post(
  "/endpoints",
  status_code=status.HTTP_201_CREATED,
)
async def create_endpoint(endpoint: EndpointCreate):
  global next_endpoint_id

  endpoint_data = {
    "id": next_endpoint_id,
    **endpoint.model_dump(),
  }

  endpoints[next_endpoint_id] = endpoint_data
  next_endpoint_id += 1

  return endpoint_data

#* List endpoints
@app.get("/endpoints")
async def list_endpoints():
  return list(endpoints.values())

#* Get an endpoint
@app.get("/endpoints/{endpoint_id}")
async def get_endpoint(endpoint_id: int):
  endpoint = endpoints.get(endpoint_id)

  if endpoint is None:
    raise HTTPException(
      status_code=404,
      detail={
        "code": "ENDPOINT_NOT_FOUND",
        "message": "Endpoint not found",
      },
    )
  
  return endpoint

#* Update an endpoint
@app.patch("/endpoints/{endpoint_id}")
async def update_endpoint(
  endpoint_id: int,
  endpoint_update: EndpointUpdate,
):
  endpoint = endpoints.get(endpoint_id)

  if endpoint is None:
    raise HTTPException(
      status_code=404,
      detail={
        "code": "ENDPOINT_NOT_FOUND",
        "message": "Endpoint not found",
      },
    )
  
  updates = endpoint_update.model_dump(exclude_unset=True)

  if not updates:
    raise HTTPException(
      status_code=400,
      detail={
        "code": "NO_FIELDS_TO_UPDATE",
        "message": "No fields to update",
      },
    )
  
  for field, value in updates.items():
    endpoint[field] = value

  return endpoint

#* Delete an endpoint
@app.delete(
  "/endpoints/{endpoint_id}",
  status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_endpoint(endpoint_id: int):
  endpoint = endpoints.get(endpoint_id)

  if endpoint is None:
    raise HTTPException(
      status_code=404,
      detail={ 
        "code": "ENDPOINT_NOT_FOUND", 
        "message": "Endpoint not found",
      },
    )
  
  del endpoints[endpoint_id]

#* Health Checker
@app.post("/endpoints/{endpoint_id}/check")
async def check_endpoint(endpoint_id: int):
  endpoint = endpoints.get(endpoint_id)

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

  return health_result
