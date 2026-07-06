"""
Services Package
================

Core business logic services for the Notification Service.

Services contain the primary application logic, orchestrating
interactions between clients, templates, and models. Each service
is designed to be independently testable through dependency injection.

Services:
    - NotificationService: Main orchestrator for the notification flow.
    - ExecutionService: Handles execution data retrieval.
    - GeminiService: AI-powered summary generation.
    - TemplateService: Jinja2 template rendering and presentation logic.
    - EmailService: SMTP email dispatch and delivery management.
    - AttachmentService: Report download and file attachment management.
"""

from app.services.attachment_service import AttachmentService
from app.services.email_service import EmailService
from app.services.execution_service import ExecutionService
from app.services.gemini_service import GeminiService
from app.services.notification_service import NotificationService
from app.services.template_service import TemplateService

__all__ = [
    "NotificationService",
    "ExecutionService",
    "GeminiService",
    "EmailService",
    "TemplateService",
    "AttachmentService",
]
