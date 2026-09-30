endpoints = {}
next_endpoint_id = 1

def create_endpoint(endpoint_data: dict):
  global next_endpoint_id

  endpoint = {
    "id": next_endpoint_id,
    **endpoint_data,
  }

  endpoints[next_endpoint_id] = endpoint
  next_endpoint_id += 1

  return endpoint

def list_endpoints():
  return list(endpoints.values())

def get_endpoint(endpoint_id: int):
  return endpoints.get(endpoint_id)

def update_endpoint(endpoint_id: int, updates: dict):
  endpoint = endpoints.get(endpoint_id)

  if endpoint is None:
    return None
  
  for field, value in updates.items():
    endpoint[field] = value

  return endpoint

def update_endpoint_health(endpoint_id: int, health: dict):
  endpoint = endpoints.get(endpoint_id)

  if endpoint is None:
    return None
  endpoint["health"] = health

  return endpoint

def delete_endpoint(endpoint_id: int):
  endpoint = endpoints.get(endpoint_id)

  if endpoint is None:
    return False
  
  del endpoints[endpoint_id]

  return True
