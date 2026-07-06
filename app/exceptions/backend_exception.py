"""
Backend Exception Definitions
=============================

This module defines the custom exceptions raised when communicating
with the TestMate backend API.
"""


class BackendException(Exception):
    """Base exception for all backend client/communication errors."""

    pass


class BackendClientError(BackendException):
    """Raised when the backend API returns a non-2xx error response.

    Attributes:
        status_code: HTTP status code returned by the backend.
        detail: Detailed error message from the backend response.
    """

    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"Backend API error {status_code}: {detail}")


class BackendConnectionError(BackendException):
    """Raised when the backend API is unreachable due to network issues."""

    pass


class BackendTimeoutError(BackendException):
    """Raised when a backend API request times out."""

    pass
