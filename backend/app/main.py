from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel

from app.checker import check_url
from app.status import build_health_result

class EndpointCreate(BaseModel):
  name: str
  url: str
  method: str

class EndpointUpdate(BaseModel):
  name: str | None = None
  url: str | None = None
  method: str | None = None

app = FastAPI()

endpoints = {}
next_endpoint_id = 1

@app.get("/health")
async def health_check():
  return {"status": "ok"}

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

@app.get("/endpoints")
async def list_endpoints():
  return list(endpoints.values())

@app.get("/endpoints/{endpoint_id}")
async def get_endpoint(endpoint_id: int):
  endpoint = endpoints.get(endpoint_id)

  if endpoint is None:
    raise HTTPException(
      status_code=404,
      detail="Endpoint not found",
    )
  
  return endpoint

@app.patch("/endpoints/{endpoint_id}")
async def update_endpoint(
  endpoint_id: int,
  endpoint_update: EndpointUpdate,
):
  endpoint = endpoints.get(endpoint_id)

  if endpoint is None:
    raise HTTPException(
      status_code=404,
      detail="Endpoint not found",
    )
  
  updates = endpoint_update.model_dump(exclude_unset=True)

  if not updates:
    raise HTTPException(
      status_code=400,
      detail="No fields to update",
    )
  
  for field, value in updates.items():
    endpoint[field] = value

  return endpoint

@app.delete(
  "/endpoints/{endpoint_id}",
  status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_endpoint(endpoint_id: int):
  endpoint = endpoints.get(endpoint_id)

  if endpoint is None:
    raise HTTPException(
      status_code=404,
      detail="Endpoint not found"
    )
  
  del endpoints[endpoint_id]

@app.post("/endpoints/{endpoint_id}/check")
async def check_endpoint(endpoint_id: int):
  endpoint = endpoints.get(endpoint_id)

  if endpoint is None:
    raise HTTPException(
      status_code=404,
      detail="Endpoint not found",
    )

  result = await check_url(endpoint["url"])
  health_result = build_health_result(result)

  return health_result
