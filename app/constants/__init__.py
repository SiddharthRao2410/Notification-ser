"""
Constants Package
=================

Consolidates all system constants and enums for the TestMate Notification Service.
"""

from app.constants.execution_status import ExecutionStatus
from app.constants.notification_constants import (
    NotificationDefaults,
    NotificationSubject,
    NotificationTemplate,
    ThemeColor,
)

__all__ = [
    "ExecutionStatus",
    "NotificationTemplate",
    "NotificationSubject",
    "ThemeColor",
    "NotificationDefaults",
]
