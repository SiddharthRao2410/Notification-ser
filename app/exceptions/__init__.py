"""
Exceptions Package
==================

Consolidates all domain-specific exception classes for the TestMate Notification Service.
"""

from app.exceptions.attachment_exception import (
    AttachmentException,
    AttachmentGenerationError,
    AttachmentStorageError,
    UnsupportedAttachmentTypeError,
)
from app.exceptions.backend_exception import (
    BackendClientError,
    BackendConnectionError,
    BackendException,
    BackendTimeoutError,
)
from app.exceptions.email_exception import (
    EmailDeliveryError,
    EmailException,
    SMTPAuthenticationError,
    SMTPConnectionError,
)
from app.exceptions.gemini_exception import (
    GeminiConnectionError,
    GeminiException,
    GeminiResponseError,
)
from app.exceptions.notification_exception import (
    MaxRetriesExceededError,
    NotificationDeliveryError,
    NotificationException,
    NotificationNotFoundError,
    TemplateException,
    TemplateRenderError,
)

__all__ = [
    "BackendException",
    "BackendClientError",
    "BackendConnectionError",
    "BackendTimeoutError",
    "EmailException",
    "EmailDeliveryError",
    "SMTPConnectionError",
    "SMTPAuthenticationError",
    "GeminiException",
    "GeminiConnectionError",
    "GeminiResponseError",
    "NotificationException",
    "NotificationNotFoundError",
    "NotificationDeliveryError",
    "MaxRetriesExceededError",
    "TemplateException",
    "TemplateRenderError",
    "AttachmentException",
    "AttachmentGenerationError",
    "AttachmentStorageError",
    "UnsupportedAttachmentTypeError",
]
