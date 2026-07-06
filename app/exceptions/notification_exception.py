"""
Notification Exception Definitions
==================================

This module defines the custom exceptions raised during notification orchestration,
lifecycle tracking, and template rendering.
"""


class NotificationException(Exception):
    """Base exception for all notification-related errors."""

    pass


class NotificationNotFoundError(NotificationException):
    """Raised when a requested notification record is not found in the datastore."""

    pass


class NotificationDeliveryError(NotificationException):
    """Raised when the orchestrator fails to deliver a notification to any recipient."""

    pass


class MaxRetriesExceededError(NotificationException):
    """Raised when a notification retry is attempted but it has exceeded max retries."""

    pass


class TemplateException(Exception):
    """Base exception for all template-related errors."""

    pass


class TemplateRenderError(TemplateException):
    """Raised when a template fails to load or render.

    Attributes:
        template_name: Name of the template that failed.
        detail: Error detail message.
    """

    def __init__(self, template_name: str, detail: str) -> None:
        self.template_name = template_name
        self.detail = detail
        super().__init__(f"Template render error for '{template_name}': {detail}")
