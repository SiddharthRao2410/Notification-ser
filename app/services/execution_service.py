"""
Execution Service
=================

Service responsible for retrieving execution data from the backend.
"""

import time
from uuid import UUID

from app.clients.backend_client import (
    BackendAuthenticationException,
    BackendResponseValidationException,
    ExecutionNotFoundException,
    IBackendClient,
)
from app.exceptions.backend_exception import (
    BackendConnectionError as BackendConnectionException,
)
from app.exceptions.backend_exception import (
    BackendTimeoutError as BackendTimeoutException,
)
from app.models.execution import ExecutionSummary
from app.utils.logger import get_logger

logger = get_logger(__name__)


class ExecutionNotFoundError(Exception):
    """Raised when an execution ID does not exist in the backend."""

    def __init__(self, execution_id: str | UUID) -> None:
        self.execution_id = execution_id
        super().__init__(f"Execution not found: {execution_id}")


class ExecutionService:
    """Service for retrieving execution data.

    Fetches execution summaries from the backend via the BackendClient.
    Does NOT perform any template, email, or business logic.
    """

    def __init__(self, backend_client: IBackendClient) -> None:
        """Initialize the ExecutionService."""
        self._backend_client = backend_client

    async def get_execution(self, execution_id: str) -> ExecutionSummary:
        """Fetch the execution summary from the backend.

        Args:
            execution_id: The execution identifier (e.g. "TM-1001").

        Returns:
            The execution summary from the backend.

        Raises:
            ValueError: If execution_id is None, empty, or whitespace.
            ExecutionNotFoundError: If the execution is not found (404).
            BackendAuthenticationException: On 401 unauthorized backend calls.
            BackendConnectionException: On network connection errors.
            BackendTimeoutException: On backend request timeout.
            BackendResponseValidationException: On backend schema mismatch.
        """
        # 1. Validation
        if (
            execution_id is None
            or not isinstance(execution_id, str)
            or not execution_id.strip()
        ):
            raise ValueError("Execution ID cannot be None, empty, or whitespace")

        logger.info("Backend request started", execution_id=execution_id)
        start_time = time.perf_counter()

        try:
            summary = await self._backend_client.get_execution_summary(
                execution_id
            )
            duration = time.perf_counter() - start_time
            logger.info(
                "Execution successfully retrieved",
                execution_id=execution_id,
                duration_seconds=f"{duration:.4f}",
                status=summary.execution_status,
                project_name=summary.project_name,
                recipient_email=summary.recipient.email,
            )
            return summary

        except ExecutionNotFoundException as e:
            duration = time.perf_counter() - start_time
            logger.error(
                "Execution not found on backend (404)",
                execution_id=execution_id,
                duration_seconds=f"{duration:.4f}",
                error=str(e),
            )
            raise ExecutionNotFoundError(execution_id) from e

        except BackendAuthenticationException as e:
            duration = time.perf_counter() - start_time
            logger.error(
                "Backend authentication failure (401)",
                execution_id=execution_id,
                duration_seconds=f"{duration:.4f}",
                error=str(e),
            )
            raise

        except BackendTimeoutException as e:
            duration = time.perf_counter() - start_time
            logger.error(
                "Backend request timed out",
                execution_id=execution_id,
                duration_seconds=f"{duration:.4f}",
                error=str(e),
            )
            raise

        except BackendConnectionException as e:
            duration = time.perf_counter() - start_time
            logger.error(
                "Backend connection failure",
                execution_id=execution_id,
                duration_seconds=f"{duration:.4f}",
                error=str(e),
            )
            raise

        except BackendResponseValidationException as e:
            duration = time.perf_counter() - start_time
            logger.error(
                "Backend response schema validation failure",
                execution_id=execution_id,
                duration_seconds=f"{duration:.4f}",
                error=str(e),
            )
            raise

        except Exception as e:
            duration = time.perf_counter() - start_time
            logger.error(
                "Unexpected backend failure",
                execution_id=execution_id,
                duration_seconds=f"{duration:.4f}",
                error=str(e),
            )
            raise ExecutionNotFoundError(execution_id) from e
