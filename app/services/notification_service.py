"""
Notification Service
====================

Main orchestrator service for the notification workflow.

This service is a PURE ORCHESTRATOR. It coordinates the following pipeline:

    1. ExecutionService → Fetch execution summary
    2. GeminiService → Generate AI summary (non-critical)
    3. TemplateService → Render email (subject + HTML)
    4. AttachmentService → Download attachments
    5. EmailService → Send email
    6. AttachmentService → Cleanup temp files

NotificationService should NEVER:
    - Build HTML
    - Select templates
    - Build subject lines
    - Call Gemini directly
    - Access the database
    - Perform business calculations
"""

import asyncio
from typing import Any
from uuid import uuid4

from app.models.attachment import Attachment
from app.models.email_content import EmailContent
from app.models.execution import ExecutionSummary
from app.schemas.notification_schema import NotificationExecutionResponse
from app.services.attachment_service import AttachmentService
from app.services.email_service import EmailService
from app.services.execution_service import ExecutionNotFoundError, ExecutionService
from app.services.gemini_service import GeminiService
from app.services.template_service import TemplateService
from app.utils.logger import get_logger

logger = get_logger(__name__)


class NotificationService:
    """Main orchestrator for the notification workflow.

    Coordinates execution fetching, AI summary generation,
    email rendering, attachment downloads, and email delivery.
    """

    def __init__(
        self,
        execution_service: ExecutionService,
        gemini_service: GeminiService,
        template_service: TemplateService,
        email_service: EmailService,
        attachment_service: AttachmentService,
    ) -> None:
        """Initialize the NotificationService."""
        self._execution_service = execution_service
        self._gemini_service = gemini_service
        self._template_service = template_service
        self._email_service = email_service
        self._attachment_service = attachment_service

    async def process_notification(
        self,
        execution_id: str,
    ) -> NotificationExecutionResponse:
        """Process a notification for a completed execution run.

        Args:
            execution_id: The execution identifier (e.g. "TM-1001").

        Returns:
            NotificationExecutionResponse with success status.
        """
        request_id = str(uuid4())

        with logger.contextualize(request_id=request_id):
            logger.info(
                "Notification Started",
                execution_id=execution_id,
                request_id=request_id,
            )

            execution = None
            attachments = None
            try:
                # 1. Fetch execution summary
                execution = await self._get_execution(execution_id)

                # 2. Prepare email content and attachments concurrently
                email_content, attachments = await self._prepare_email(execution)

                # 3. Send email
                delivery = await self._send_email(execution, email_content, attachments)

                # 4. Log completion metrics
                logger.info(
                    "Notification Completed",
                    execution_id=execution.execution_id,
                    recipient=execution.recipient.email,
                    message_id=delivery.message_id,
                    provider=getattr(delivery, "provider", "Unknown"),
                    latency=delivery.latency,
                    attachment_count=len(attachments) if attachments else 0,
                )

                return NotificationExecutionResponse(
                    success=delivery.success,
                    requestId=request_id,
                    executionId=execution.execution_id,
                    message=(
                        "Notification sent successfully"
                        if delivery.success
                        else "Notification delivery failed"
                    ),
                )
            finally:
                # 5. Clean up temporary attachment files
                await self._cleanup(execution_id, attachments)

    async def _get_execution(self, execution_id: str) -> ExecutionSummary:
        """Retrieve execution summary from the backend service."""
        execution = await self._execution_service.get_execution(execution_id)
        if not execution:
            raise ExecutionNotFoundError(execution_id)

        logger.info(
            "Execution fetched successfully",
            execution_id=execution.execution_id,
            project_name=execution.project_name,
            status=execution.execution_status,
            recipient=execution.recipient.email,
        )
        return execution

    async def _prepare_email(
        self,
        execution: ExecutionSummary,
    ) -> tuple[EmailContent, list[Attachment]]:
        """Run summary generation and attachment generation concurrently, then render email."""
        ai_task = self._gemini_service.generate_summary(execution)
        attachment_task = self._attachment_service.generate_attachments(execution)

        results = await asyncio.gather(ai_task, attachment_task, return_exceptions=True)

        ai_res = results[0]
        ai_summary: str | None = None
        if isinstance(ai_res, str):
            ai_summary = ai_res
        elif isinstance(ai_res, Exception):
            logger.error(
                "Gemini summary generation raised an exception",
                error=str(ai_res),
            )

        att_res = results[1]
        attachments: list[Attachment] = []
        if isinstance(att_res, list):
            attachments = att_res
        elif isinstance(att_res, Exception):
            logger.error(
                "Attachment generation raised an exception",
                error=str(att_res),
            )

        email_content = self._template_service.render_email(execution, ai_summary)
        return email_content, attachments


    async def _send_email(
        self,
        execution: ExecutionSummary,
        email_content: EmailContent,
        attachments: list[Attachment],
    ) -> Any:
        """Coordinate with the EmailService to dispatch the constructed message."""
        try:
            delivery = await self._email_service.send_email(
                to_email=execution.recipient.email,
                to_name=execution.recipient.name,
                subject=email_content.subject,
                html_body=email_content.html,
                attachments=attachments if attachments else None,
            )
        except Exception as e:
            logger.error(
                "Failed to send notification email",
                execution_id=execution.execution_id,
                recipient=execution.recipient.email,
                error=str(e),
            )

            class FailedDeliveryResult:
                def __init__(self, err_msg: str) -> None:
                    self.success = False
                    self.message_id = None
                    self.latency = 0.0
                    self.provider = "Unknown"
                    self.error_message = err_msg

            return FailedDeliveryResult(str(e))

        # Handle backward compatibility if the service returned a bool
        if isinstance(delivery, bool):
            class DeliveryResultMock:
                def __init__(self, success: bool) -> None:
                    self.success = success
                    self.message_id = "mock-message-id"
                    self.latency = 0.0
                    self.provider = "SMTP"

            return DeliveryResultMock(delivery)

        class DeliveryResultWrapper:
            def __init__(self, orig_delivery: Any) -> None:
                self._orig = orig_delivery
                self.success = orig_delivery.success
                self.message_id = orig_delivery.message_id
                self.provider = getattr(orig_delivery, "provider", "Unknown")
                self.latency = getattr(orig_delivery, "latency", None)
                if self.latency is None:
                    self.latency = getattr(orig_delivery, "latency_ms", 0.0)

            def __getattr__(self, name: str) -> Any:
                return getattr(self._orig, name)

        return DeliveryResultWrapper(delivery)

    async def _cleanup(
        self,
        execution_id: str,
        attachments: list[Attachment] | None,
    ) -> None:
        """Clean up local temporary folder/files created for attachments."""
        try:
            if hasattr(self._attachment_service, "cleanup_execution"):
                await self._attachment_service.cleanup_execution(execution_id)
            elif hasattr(self._attachment_service, "cleanup_temp_files"):
                await self._attachment_service.cleanup_temp_files()
        except Exception as e:
            logger.error(
                "Failed to clean up temporary attachment files",
                execution_id=execution_id,
                error=str(e),
            )

