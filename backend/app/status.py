SLOW_THRESHOLD = 1.0

def classify_status(
  status_code: int | None,
  latency: float,
  error: str | None = None
) -> str:
  if error is not None:
    return "down"
  
  if 200 <= status_code < 300:
    if latency >= SLOW_THRESHOLD:
      return "slow"
    
    return "operational"
  
  if 400 <= status_code < 600:
    return "down"
  
  return "unknown"

def build_health_result(result: dict) -> dict:
  status_code = result["status_code"]
  response_time = result["response_time"]
  error = result.get("error")

  status = classify_status(
    status_code=status_code,
    latency=response_time,
    error=error,
  )

  health_result = {
    "status": status,
    "latency_ms": round(response_time * 1000),
    "status_code": status_code,
  }

  if error is not None:
    health_result["error"] = error

  return health_result
