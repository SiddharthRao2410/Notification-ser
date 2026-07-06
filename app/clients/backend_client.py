"""
Backend Client
==============

HTTP client for communicating with the TestMate backend API.

This client fetches execution summaries from the backend.
It uses ``httpx`` for async HTTP communication and handles authentication,
timeouts, retries using ``tenacity``, and error mapping.
"""

import time
from abc import ABC, abstractmethod
from typing import Any
from uuid import uuid4

import httpx
from pydantic import ValidationError

from app.config.settings import Settings, get_settings
from app.exceptions.backend_exception import (
    BackendClientError,
    BackendConnectionError,
    BackendException,
    BackendTimeoutError,
)
from app.models.execution import ExecutionSummary
from app.utils.logger import get_logger

logger = get_logger(__name__)


# ── Custom Exceptions ────────────────────────────────────────────────
class BackendResponseValidationException(BackendException):
    """Raised when the backend response fails validation against the Pydantic model."""

    pass


class BackendBadRequestException(BackendClientError):
    """Raised when the backend API returns a 400 Bad Request error."""

    pass


class BackendAuthenticationException(BackendClientError):
    """Raised when the backend API returns a 401 Unauthorized error."""

    pass


class BackendAuthorizationException(BackendClientError):
    """Raised when the backend API returns a 403 Forbidden error."""

    pass


class ExecutionNotFoundException(BackendClientError):
    """Raised when the backend API returns a 404 Not Found error."""

    pass


class BackendRateLimitException(BackendClientError):
    """Raised when the backend API returns a 429 Too Many Requests error."""

    pass


class BackendServerException(BackendClientError):
    """Raised when the backend API returns a 5xx Server Error."""

    pass


class IBackendClient(ABC):
    """Interface for the TestMate backend API client.

    All backend communication must go through this interface to
    enable mocking in tests and swapping implementations.
    """

    @abstractmethod
    async def get_execution_summary(self, execution_id: str) -> ExecutionSummary:
        """Fetch execution summary from the TestMate backend."""
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the backend API is reachable and healthy."""
        ...

    async def __aenter__(self) -> "IBackendClient":
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        raise NotImplementedError


def _log_retry_attempt(retry_state: Any) -> None:
    """Loguru-compatible logging callback for tenacity retries."""
    logger.warning(
        "Retrying BackendClient request",
        attempt=retry_state.attempt_number,
        next_delay=(
            retry_state.next_action.sleep if retry_state.next_action else None
        ),
        exception=(
            str(retry_state.outcome.exception())
            if retry_state.outcome.failed
            else None
        ),
    )


class BackendClient(IBackendClient):
    """Concrete implementation of the TestMate backend API client.

    Uses ``httpx.AsyncClient`` for performant async HTTP requests
    with connection pooling, timeouts, and tenacity-based retries.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        """Initialize the backend client.

        Args:
            settings: Application settings. If not provided, loads from
                environment via ``get_settings()``.
        """
        self._settings = settings or get_settings()
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> "BackendClient":
        await self._get_client()
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        await self.close()

    async def _get_client(self) -> httpx.AsyncClient:
        """Return or create the shared httpx client."""
        if self._client is None or self._client.is_closed:
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": (
                    f"{self._settings.service_name}"
                    f"/{self._settings.service_version}"
                ),
            }
            if self._settings.backend_token:
                headers["Authorization"] = (
                    f"Bearer {self._settings.backend_token}"
                )

            self._client = httpx.AsyncClient(
                base_url=self._settings.backend_base_url,
                timeout=httpx.Timeout(
                    float(self._settings.backend_request_timeout)
                ),
                headers=headers,
            )
        return self._client

    async def _send_request(
        self, method: str, url: str, **kwargs: Any
    ) -> httpx.Response:
        """Send HTTP request with retry logic and error mapping."""
        from tenacity import AsyncRetrying, stop_after_attempt, wait_exponential

        retry_count = getattr(self._settings, "backend_retry_count", 3)

        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(retry_count),
            wait=wait_exponential(multiplier=1, min=2, max=10),
            before_sleep=_log_retry_attempt,
            reraise=True,
        ):
            with attempt:
                return await self._send_request_internal(method, url, **kwargs)

        raise BackendClientError(0, "Unexpected exit from retry loop")

    async def _send_request_internal(
        self, method: str, url: str, **kwargs: Any
    ) -> httpx.Response:
        """Perform the actual HTTP call, logging latency and request ID."""
        client = await self._get_client()
        request_id = str(uuid4())
        start_time = time.perf_counter()

        logger.info(
            "Sending request to backend",
            method=method,
            url=url,
            request_id=request_id,
        )
        try:
            response = await client.request(method, url, **kwargs)
            if response.is_error:
                logger.error(
                    "Backend returned error response",
                    status_code=response.status_code,
                    body=response.text,
                    request_id=request_id,
                )
                self._handle_http_error(response.status_code, response.text)
            return response
        except httpx.TimeoutException as te:
            logger.error(
                "Backend request timed out", error=str(te), request_id=request_id
            )
            raise BackendTimeoutError(
                f"Request to backend timed out: {te!s}"
            ) from te
        except httpx.RequestError as re:
            logger.error(
                "Backend connection failure", error=str(re), request_id=request_id
            )
            raise BackendConnectionError(
                f"Failed to connect to backend: {re!s}"
            ) from re
        finally:
            latency_ms = (time.perf_counter() - start_time) * 1000.0
            logger.info(
                "Request latency logged",
                method=method,
                url=url,
                request_id=request_id,
                latency_ms=f"{latency_ms:.2f}",
            )

    def _handle_http_error(self, status_code: int, detail: str) -> None:
        """Map HTTP error status codes to custom backend exceptions."""
        if status_code == 400:
            raise BackendBadRequestException(status_code, detail)
        if status_code == 401:
            raise BackendAuthenticationException(status_code, detail)
        if status_code == 403:
            raise BackendAuthorizationException(status_code, detail)
        if status_code == 404:
            raise ExecutionNotFoundException(status_code, detail)
        if status_code == 429:
            raise BackendRateLimitException(status_code, detail)
        if 500 <= status_code < 600:
            raise BackendServerException(status_code, detail)
        raise BackendClientError(status_code, detail)

    async def get_execution_summary(
        self, execution_id: str
    ) -> ExecutionSummary:
        """Fetch execution summary from the TestMate backend."""
        logger.info(
            "Fetching execution summary", execution_id=execution_id
        )
        endpoint_template = getattr(
            self._settings,
            "execution_summary_endpoint",
            "/api/v1/notifications/executions/{executionId}",
        )
        url = endpoint_template.format(
            executionId=execution_id, execution_id=execution_id
        )
        response = await self._send_request("GET", url)
        data = response.json()
        try:
            return ExecutionSummary.model_validate(data)
        except ValidationError as ve:
            logger.error(
                "Validation error parsing execution summary", error=str(ve)
            )
            raise BackendResponseValidationException(
                f"Validation error parsing backend response: {ve!s}"
            ) from ve

    async def health_check(self) -> bool:
        """Check if backend API is reachable and healthy."""
        logger.debug("Checking backend status")
        endpoint = getattr(self._settings, "backend_health_endpoint", "/health")
        timeout = float(self._settings.backend_request_timeout)
        try:
            client = await self._get_client()
            response = await client.get(endpoint, timeout=timeout)
            return response.status_code == 200
        except Exception as e:
            logger.error("Backend health check failed", error=str(e))
            return False

    async def close(self) -> None:
        """Close the underlying HTTP client and release resources."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            logger.debug("Backend client connection closed")
