"""
Gemini Exception Definitions
=============================

Custom exceptions raised during Gemini AI summary generation.
"""


class GeminiException(Exception):
    """Base exception for all Gemini AI-related errors."""

    pass


class GeminiConnectionError(GeminiException):
    """Raised when the Gemini API is unreachable."""

    pass


class GeminiResponseError(GeminiException):
    """Raised when the Gemini API returns an invalid or empty response."""

    pass
