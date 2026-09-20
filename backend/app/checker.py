import time

import httpx

REQUEST_TIMEOUT = 5.0

async def check_url(url: str):
  start = time.perf_counter()

  timeout = httpx.Timeout(REQUEST_TIMEOUT)

  try:
    async with httpx.AsyncClient(timeout=timeout) as client:
      response = await client.get(url)
  except httpx.TimeoutException:
    end = time.perf_counter()
    response_time = end - start

    return {
      "status_code": None,
      "response_time": response_time,
      "error": "timeout",
    }
  except httpx.ConnectError:
    end = time.perf_counter()
    response_time = end - start

    return {
      "status_code": None,
      "response_time": response_time,
      "error": "connection_error",
    }
  
  except httpx.RemoteProtocolError:
    end = time.perf_counter()
    response_time = end - start

    return {
      "status_code": None,
      "response_time": response_time,
      "error": "invalid_response",
    }
  
  end = time.perf_counter()
  response_time = end - start

  return {
    "status_code": response.status_code,
    "response_time": response_time,
  }
