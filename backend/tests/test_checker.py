import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import httpx

from app.checker import check_url


def test_check_url_returns_http_status_and_response_time():
  mock_response = MagicMock()
  mock_response.status_code = 200

  mock_client = MagicMock()
  mock_client.get = AsyncMock(return_value=mock_response)

  mock_client_context = MagicMock()
  mock_client_context.__aenter__.return_value = mock_client
  mock_client_context.__aexit__.return_value = False

  with (
    patch("app.checker.httpx.AsyncClient", return_value=mock_client_context),
    patch("app.checker.time.perf_counter", side_effect=[10.0, 10.125]),
  ):
    result = asyncio.run(check_url("https://example.com"))

  assert result == {
    "status_code": 200,
    "response_time": 0.125,
  }

  mock_client.get.assert_awaited_once_with("https://example.com")

def test_check_url_returns_timeout_error():
  mock_client = MagicMock()
  mock_client.get = AsyncMock(
    side_effect=httpx.TimeoutException("Request timed out")
  )

  mock_client_context = MagicMock()
  mock_client_context.__aenter__.return_value = mock_client
  mock_client_context.__aexit__.return_value = False

  with (
    patch("app.checker.httpx.AsyncClient", return_value=mock_client_context),
    patch("app.checker.time.perf_counter", side_effect=[10.0, 10.5]),
  ):
    result = asyncio.run(check_url("https://example.com"))

  assert result == {
    "status_code": None,
    "response_time": 0.5,
    "error": "timeout",
  }

def test_check_url_returns_connection_error():
  mock_client = MagicMock()
  mock_client.get = AsyncMock(
    side_effect=httpx.ConnectError("Connection failed")
  )

  mock_client_context = MagicMock()
  mock_client_context.__aenter__.return_value = mock_client
  mock_client_context.__aexit__.return_value = False

  with (
    patch("app.checker.httpx.AsyncClient", return_value=mock_client_context),
    patch("app.checker.time.perf_counter", side_effect=[10.0, 10.25]),
  ):
    result = asyncio.run(check_url("https://example.com"))

  assert result == {
    "status_code": None,
    "response_time": 0.25,
    "error": "connection_error",
  }

def test_check_url_returns_invalid_response_error():
  mock_client = MagicMock()
  mock_client.get = AsyncMock(
    side_effect=httpx.RemoteProtocolError("Invalid response")
  )

  mock_client_context = MagicMock()
  mock_client_context.__aenter__.return_value = mock_client
  mock_client_context.__aexit__.return_value = False

  with (
    patch("app.checker.httpx.AsyncClient", return_value=mock_client_context),
    patch("app.checker.time.perf_counter", side_effect=[10.0, 10.75]),
  ):
    result = asyncio.run(check_url("https://example.com"))

  assert result == {
    "status_code": None,
    "response_time": 0.75,
    "error": "invalid_response",
  }
