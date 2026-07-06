"""
TestMate Notification Service
=============================

A production-grade notification microservice for the TestMate AI Testing Platform.

This service is responsible for:
    - Receiving execution completion webhooks from the TestMate backend.
    - Fetching detailed execution data from the TestMate backend API.
    - Generating professional HTML email notifications using Jinja2 templates.
    - Dispatching email notifications via SMTP.
    - Logging all notification activity for audit and debugging.

Architecture:
    Clean Architecture with clear separation of concerns:
        - Controllers: FastAPI route handlers (thin layer).
        - Services: Core business logic orchestration.
        - Clients: External API communication (TestMate backend).
        - Models: Domain entities and data structures.
        - Schemas: Pydantic request/response validation schemas.
        - Templates: Jinja2 HTML email templates.
        - Utilities: Cross-cutting concerns (logging, helpers).
        - Configuration: Environment-based settings management.

Author: TestMate Engineering
Version: 0.1.0
"""

__version__ = "0.1.0"
__service_name__ = "testmate-notification-service"
