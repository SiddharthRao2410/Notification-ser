from app.clients.backend_client import BackendClient
from app.config.settings import get_settings
from app.services.attachment_service import AttachmentService
from app.services.email_service import EmailService
from app.services.execution_service import ExecutionService
from app.services.gemini_service import GeminiService
from app.services.notification_service import NotificationService
from app.services.template_service import TemplateService


def get_notification_service() -> NotificationService:
    """Provides a NotificationService instance with all its dependencies."""
    settings = get_settings()
    backend_client = BackendClient(settings=settings)
    execution_service = ExecutionService(backend_client=backend_client)
    gemini_service = GeminiService(settings=settings)
    template_service = TemplateService(settings=settings)
    email_service = EmailService(settings=settings)
    attachment_service = AttachmentService(settings=settings)

    return NotificationService(
        execution_service=execution_service,
        gemini_service=gemini_service,
        template_service=template_service,
        email_service=email_service,
        attachment_service=attachment_service,
    )
