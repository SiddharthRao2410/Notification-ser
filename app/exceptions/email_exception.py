"""
Email Exception Definitions
===========================

This module defines the custom exceptions raised during email construction,
formatting, and dispatching.
"""


class EmailException(Exception):
    """Base exception for all email-related errors."""

    pass


class EmailDeliveryError(EmailException):
    """Raised when email delivery fails after all retry attempts.

    Attributes:
        recipient: The target email address.
        detail: Error detail message.
    """

    def __init__(self, recipient: str, detail: str) -> None:
        self.recipient = recipient
        self.detail = detail
        super().__init__(f"Email delivery failed for {recipient}: {detail}")


class SMTPConnectionError(EmailException):
    """Raised when a connection to the SMTP server cannot be established."""

    pass


class SMTPAuthenticationError(EmailException):
    """Raised when SMTP authentication credentials are rejected."""

    pass
