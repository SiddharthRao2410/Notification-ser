"""
Models Package
==============

Domain entity models for the Notification Service.

These models represent the core data structures used throughout the
service. They are intentionally decoupled from API schemas (which
live in ``app.schemas``) to maintain clean architecture boundaries.

Models:
    - Execution: Represents a test execution run (internal).
    - ExecutionSummary: Backend API response model for notification data.
    - EmailContent: Rendered email subject + HTML body.
    - Notification: Represents a notification record.
    - Attachment: Represents an email attachment.
    - FailureSummary: Summarizes test case failures.
    - User: Represents a user who receives notifications.
"""

from app.models.attachment import Attachment, AttachmentType
from app.models.email_content import EmailContent
from app.models.execution import Execution, ExecutionStatus, ExecutionSummary
from app.models.failure_summary import FailureSeverity, FailureSummary
from app.models.notification import Notification, NotificationChannel, NotificationStatus
from app.models.user import User

__all__ = [
    "Execution",
    "ExecutionStatus",
    "ExecutionSummary",
    "EmailContent",
    "Notification",
    "NotificationStatus",
    "NotificationChannel",
    "Attachment",
    "AttachmentType",
    "FailureSummary",
    "FailureSeverity",
    "User",
]
