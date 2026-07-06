"""
Notification Model
==================

Domain model representing a notification record in the system.

Each Notification tracks the lifecycle of a single notification dispatch,
including the channel used, delivery status, retry attempts, and any
error information. This model serves as the audit trail for all
notification activity.

Lifecycle:
    PENDING → PROCESSING → SENT / FAILED / RETRYING
"""

from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class NotificationStatus(StrEnum):
    """Delivery status of a notification.

    Attributes:
        PENDING: Notification has been created but not yet processed.
        PROCESSING: Notification is currently being assembled and sent.
        SENT: Notification was successfully delivered.
        FAILED: Notification delivery failed after all retries.
        RETRYING: Notification delivery failed and is being retried.
    """

    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    SENT = "SENT"
    FAILED = "FAILED"
    RETRYING = "RETRYING"


class NotificationChannel(StrEnum):
    """Supported notification delivery channels.

    Attributes:
        EMAIL: Email via SMTP.
        SLACK: Slack webhook integration (future).
        WEBHOOK: Generic webhook callback (future).
    """

    EMAIL = "EMAIL"
    SLACK = "SLACK"
    WEBHOOK = "WEBHOOK"


class Notification(BaseModel):
    """Domain model for a notification record.

    Attributes:
        id: Unique identifier of the notification.
        execution_id: ID of the execution this notification is for.
        channel: Delivery channel used.
        status: Current delivery status.
        recipient_email: Target email address.
        recipient_name: Display name of the recipient.
        subject: Email subject line.
        template_name: Name of the Jinja2 template used.
        retry_count: Number of delivery attempts made.
        max_retries: Maximum number of delivery retries allowed.
        error_message: Error details if delivery failed.
        sent_at: Timestamp when notification was successfully sent.
        created_at: Record creation timestamp.
        updated_at: Record last-updated timestamp.
    """

    id: UUID = Field(
        default_factory=uuid4,
        description="Unique identifier of the notification",
    )
    execution_id: UUID | str = Field(
        ...,
        description="ID of the associated execution",
    )
    channel: NotificationChannel = Field(
        default=NotificationChannel.EMAIL,
        description="Delivery channel",
    )
    status: NotificationStatus = Field(
        default=NotificationStatus.PENDING,
        description="Current delivery status",
    )
    recipient_email: str = Field(
        ...,
        description="Target email address",
        min_length=5,
        max_length=320,
    )
    recipient_name: str | None = Field(
        default=None,
        description="Display name of the recipient",
        max_length=255,
    )
    subject: str | None = Field(
        default=None,
        description="Email subject line",
        max_length=998,  # RFC 2822 limit
    )
    template_name: str | None = Field(
        default=None,
        description="Name of the Jinja2 template used for rendering",
    )
    retry_count: int = Field(
        default=0,
        description="Number of delivery attempts made",
        ge=0,
    )
    max_retries: int = Field(
        default=3,
        description="Maximum allowed delivery retries",
        ge=0,
    )
    error_message: str | None = Field(
        default=None,
        description="Error details from the last failed delivery attempt",
    )
    sent_at: datetime | None = Field(
        default=None,
        description="Timestamp when notification was delivered",
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Record creation timestamp",
    )
    updated_at: datetime | None = Field(
        default=None,
        description="Record last-updated timestamp",
    )

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                "execution_id": "550e8400-e29b-41d4-a716-446655440000",
                "channel": "EMAIL",
                "status": "SENT",
                "recipient_email": "john@testmate.ai",
                "recipient_name": "John Doe",
                "subject": "TestMate: Execution Completed — MyProject",
                "template_name": "success.html",
                "retry_count": 0,
            }
        },
    }
