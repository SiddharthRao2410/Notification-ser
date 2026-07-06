"""
Controllers Package
===================

FastAPI route handlers (controllers) for the Notification Service.

Controllers are a thin layer responsible for:
    - Accepting and validating HTTP requests.
    - Delegating to the appropriate service.
    - Formatting and returning HTTP responses.

Controllers should contain NO business logic.
"""

from app.controllers.notification_controller import router as notification_router

__all__ = ["notification_router"]
