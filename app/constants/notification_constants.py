"""
Notification Constants
======================

Defines the configuration, templates, styles, and default values
associated with the notification pipeline.
"""

from enum import StrEnum


class NotificationTemplate(StrEnum):
    """Jinja2 email templates mapped to execution states."""

    COMPLETED = "execution_completed.html"
    FAILED = "execution_failed.html"
    CANCELLED = "execution_cancelled.html"


class NotificationSubject(StrEnum):
    """Email subject lines formatted with execution details.

    These reflect the EXECUTION status, not test results.
    An execution with 5 failed tests out of 245 is still COMPLETED.
    """

    COMPLETED = "Execution Completed ✅ — {project_name}"
    FAILED = "Execution Failed ❌ — {project_name}"
    CANCELLED = "Execution Cancelled 🚫 — {project_name}"


class ThemeColor(StrEnum):
    """Hex color codes matching status colors used across templates."""

    COMPLETED = "#10b981"
    COMPLETED_DARK = "#059669"
    FAILED = "#ef4444"
    FAILED_DARK = "#dc2626"
    CANCELLED = "#6b7280"
    CANCELLED_DARK = "#4b5563"


class NotificationDefaults(StrEnum):
    """Default values for email rendering context variables."""

    RECIPIENT_NAME = "there"
    COMPANY_NAME = "TestMate"
    SUPPORT_EMAIL = "support@testmate.ai"
    COMPANY_LOGO_URL = "https://assets.testmate.ai/logo.png"
