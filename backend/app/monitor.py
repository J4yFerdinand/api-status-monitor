import asyncio

from app.checker import check_url
from app.config import POLL_INTERVAL
from app.status import build_health_result
from app.storage import (
  list_endpoints,
  record_health_check,
  update_endpoint_health,
)


async def monitor():
  try:
    while True:
      endpoints = list_endpoints()

      for endpoint in endpoints:
        result = await check_url(str(endpoint["url"]))
        health_result = build_health_result(result)

        update_endpoint_health(
          endpoint["id"],
          health_result,
        )

        record_health_check(
          endpoint["id"],
          health_result,
        )

        print(f"Checking {endpoint['name']}...")
        print(health_result)

      print("Waiting...")
      await asyncio.sleep(POLL_INTERVAL)

  except asyncio.CancelledError:
    print("Monitor cancelled.")
    raise

if __name__ == "__main__":
  asyncio.run(monitor())
