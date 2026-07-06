"""
Notification Schemas
====================

Pydantic schemas for the notification API endpoint.

These schemas define the request and response contracts for the
``POST /api/v1/notifications`` endpoint.
"""

from pydantic import BaseModel, Field


class NotificationExecutionRequest(BaseModel):
    """Request schema for triggering execution notifications.

    The backend sends this to trigger a notification email.
    Only the execution ID is required — the Notification Service
    fetches all other details from the backend.
    """

    execution_id: str = Field(..., alias="executionId")

    model_config = {
        "populate_by_name": True,
        "json_schema_extra": {
            "example": {
                "executionId": "TM-1001",
            }
        },
    }


class NotificationExecutionResponse(BaseModel):
    """Response schema for triggered execution notifications."""

    success: bool
    request_id: str = Field(..., alias="requestId")
    execution_id: str = Field(..., alias="executionId")
    message: str = Field(
        default="Notification processed",
        description="Human-readable status message",
    )

    model_config = {
        "populate_by_name": True,
        "json_schema_extra": {
            "example": {
                "success": True,
                "requestId": "402e8400-e29b-41d4-a716-446655440001",
                "executionId": "TM-1001",
                "message": "Notification sent successfully",
            }
        },
    }
