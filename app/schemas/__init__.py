"""
Schemas Package
===============

Pydantic schemas for API request/response validation.

Schemas are intentionally separate from domain models to allow independent
evolution of the API contract and internal domain representation.

Schemas:
    - NotificationExecutionRequest: Trigger notification endpoint request.
    - NotificationExecutionResponse: Trigger notification endpoint response.
    - ExecutionResponse: Execution data transfer object from backend API.
"""

from app.schemas.execution_schema import (
    ExecutionResponse,
    FailureSummaryResponse,
    UserResponse,
)
from app.schemas.notification_schema import (
    NotificationExecutionRequest,
    NotificationExecutionResponse,
)

__all__ = [
    "NotificationExecutionRequest",
    "NotificationExecutionResponse",
    "ExecutionResponse",
    "FailureSummaryResponse",
    "UserResponse",
]
