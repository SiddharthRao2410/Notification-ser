"""
Logging Configuration
=====================

Centralized logging setup using Loguru for the TestMate Notification Service.

Features:
    - Structured JSON logging for production environments.
    - Human-readable colored output for development.
    - Automatic log rotation and retention.
    - Correlation ID support for request tracing.
    - Module-level logger access.

Usage:
    >>> from app.utils.logger import logger
    >>> logger.info("Notification sent", execution_id="abc-123", recipient="user@example.com")

Configuration:
    Log level and format are controlled via environment variables:
        - LOG_LEVEL: DEBUG, INFO, WARNING, ERROR, CRITICAL
        - LOG_FORMAT: json, text
"""

import sys
from typing import Any

from loguru import logger

from app.config.settings import get_settings


def setup_logging() -> None:
    """Configure Loguru for the application.

    Removes default Loguru handlers and configures new ones based
    on application settings. In production, outputs structured JSON
    logs. In development, outputs human-readable colored logs.

    Side Effects:
        - Removes all existing Loguru handlers.
        - Adds new handler(s) based on configuration.
    """
    settings = get_settings()

    # Remove default handler
    logger.remove()

    # ── Determine format ─────────────────────────────────────────
    if settings.log_format == "json":
        # Structured JSON for production log aggregation (ELK, Datadog, etc.)
        log_format = (
            '{{"timestamp":"{time:YYYY-MM-DDTHH:mm:ss.SSSZ}",'
            '"level":"{level}",'
            '"service":"{extra[service]}",'
            '"module":"{module}",'
            '"function":"{function}",'
            '"line":{line},'
            '"message":"{message}",'
            '"extra":{extra}}}'
        )
    else:
        # Human-readable colored output for development
        log_format = (
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{module}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "<level>{message}</level> | "
            "{extra}"
        )

    # ── Add handlers ─────────────────────────────────────────────
    # Console handler (stdout)
    logger.add(
        sys.stdout,
        format=log_format,
        level=settings.log_level,
        colorize=settings.log_format == "text",
        serialize=False,
        backtrace=settings.app_debug,
        diagnose=settings.app_debug,
    )

    # File handler with rotation (always enabled)
    logger.add(
        "logs/notification_service.log",
        format=log_format,
        level=settings.log_level,
        rotation="50 MB",
        retention="30 days",
        compression="gz",
        serialize=False,
        backtrace=True,
        diagnose=False,
        enqueue=True,  # Thread-safe async writing
    )

    # Bind default context
    logger.configure(
        extra={
            "service": "testmate-notification-service",
            "environment": settings.app_env,
        }
    )

    logger.info(
        "Logging initialized",
        level=settings.log_level,
        format_type=settings.log_format,
        environment=settings.app_env,
    )


def get_logger(module_name: str) -> Any:
    """Return a logger instance bound to a specific module name.

    Args:
        module_name: The name of the module requesting a logger.
            Typically ``__name__`` from the calling module.

    Returns:
        A Loguru logger instance with the module name bound as context.

    Example:
        >>> log = get_logger(__name__)
        >>> log.info("Processing notification", notification_id="xyz")
    """
    return logger.bind(module=module_name)


# ── Module Exports ───────────────────────────────────────────────────
__all__ = ["logger", "setup_logging", "get_logger"]
