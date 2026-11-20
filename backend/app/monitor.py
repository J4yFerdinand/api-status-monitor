import asyncio
import logging

from app.checker import check_url
from app.config import POLL_INTERVAL
from app.metrics import record_check, set_monitor_running
from app.status import build_health_result
from app.storage import (
  list_endpoints,
  record_health_check,
  update_endpoint_health,
)

logger = logging.getLogger(__name__)

async def monitor():
  logger.info("Monitor started")
  set_monitor_running(True)

  try:
    while True:
      endpoints = list_endpoints()

      for endpoint in endpoints:
        logger.info("Checking %s...", endpoint["name"])

        result = await check_url(str(endpoint["url"]))
        health_result = build_health_result(result)

        record_check(
          status=health_result["status"],
          duration=result["response_time"]
        )

        if health_result["status"] == "down":
          logger.warning(
            "Endpoint %s is down: %s",
            endpoint["name"],
            health_result,
          )

        update_endpoint_health(
          endpoint["id"],
          health_result,
        )

        record_health_check(
          endpoint["id"],
          health_result,
        )

        logger.debug("Health check result: %s", health_result)

      logger.debug("Waiting for next monitoring cycle...")
      await asyncio.sleep(POLL_INTERVAL)

  except asyncio.CancelledError:
    logger.info("Monitor cancelled.")
    raise

  except Exception:
    logger.exception("Unexpected error in monitoring cycle")
    raise

  finally:
    set_monitor_running(False)

if __name__ == "__main__":
  asyncio.run(monitor())
