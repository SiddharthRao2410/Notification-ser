"""
Unit Tests — NotificationService
=================================

Tests for the main notification orchestrator service.
"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from app.models.email_content import EmailContent
from app.models.execution import (
    ExecutionDetails,
    ExecutionSummary,
    Recipient,
    ReportLinks,
    TestSummary,
)
from app.schemas.notification_schema import NotificationExecutionResponse
from app.services.notification_service import NotificationService


class TestNotificationService:
    """Test suite for NotificationService."""

    @pytest.fixture
    def mock_services(self):
        """Create mock instances of all sub-services."""
        return {
            "execution_service": AsyncMock(),
            "gemini_service": AsyncMock(),
            "template_service": MagicMock(),
            "email_service": AsyncMock(),
            "attachment_service": AsyncMock(),
        }

    @pytest.fixture
    def notification_service(self, mock_services):
        """Create a NotificationService with mocked dependencies."""
        return NotificationService(
            execution_service=mock_services["execution_service"],
            gemini_service=mock_services["gemini_service"],
            template_service=mock_services["template_service"],
            email_service=mock_services["email_service"],
            attachment_service=mock_services["attachment_service"],
        )

    @pytest.fixture
    def sample_summary(self) -> ExecutionSummary:
        """Provide a sample ExecutionSummary for tests."""
        return ExecutionSummary(
            execution_id="TM-1001",
            execution_status="COMPLETED",
            project_name="TestMate UI",
            recipient=Recipient(name="John Doe", email="john@testmate.ai"),
            execution=ExecutionDetails(
                started_at="2026-06-15T22:00:00Z",
                completed_at="2026-06-15T22:05:30Z",
                duration="5m 12s",
                environment="staging",
                browser="chromium",
            ),
            summary=TestSummary(
                total_tests=10,
                passed=10,
                failed=0,
                skipped=0,
                pass_percentage=100.0,
            ),
            report=ReportLinks(
                dashboard_url="https://app.testmate.ai/executions/TM-1001",
                report_url="https://app.testmate.ai/reports/TM-1001",
                logs_url="https://app.testmate.ai/logs/TM-1001",
                screenshots_url="https://app.testmate.ai/screenshots/TM-1001",
            ),
            top_failures=[],
        )

    @pytest.mark.asyncio
    async def test_process_notification_success(
        self,
        notification_service: NotificationService,
        mock_services,
        sample_summary,
    ):
        """Test successful notification processing with AI summary."""
        mock_services["execution_service"].get_execution.return_value = sample_summary
        mock_services["gemini_service"].generate_summary.return_value = "AI summary text"
        mock_services["template_service"].render_email.return_value = EmailContent(
            subject="Execution Completed ✅",
            html="<html>Success</html>",
        )
        mock_services["email_service"].send_email.return_value = True
        mock_services["attachment_service"].generate_attachments.return_value = []

        response = await notification_service.process_notification("TM-1001")

        assert isinstance(response, NotificationExecutionResponse)
        assert response.success is True
        assert response.execution_id == "TM-1001"
        assert response.request_id is not None

        # Verify calls
        mock_services["execution_service"].get_execution.assert_called_once_with("TM-1001")
        mock_services["gemini_service"].generate_summary.assert_called_once_with(sample_summary)
        mock_services["template_service"].render_email.assert_called_once_with(
            sample_summary, "AI summary text"
        )
        mock_services["email_service"].send_email.assert_called_once_with(
            to_email="john@testmate.ai",
            to_name="John Doe",
            subject="Execution Completed ✅",
            html_body="<html>Success</html>",
            attachments=None,
        )

    @pytest.mark.asyncio
    async def test_process_notification_without_ai_summary(
        self,
        notification_service: NotificationService,
        mock_services,
        sample_summary,
    ):
        """Test notification processing continues even if Gemini fails."""
        mock_services["execution_service"].get_execution.return_value = sample_summary
        mock_services["gemini_service"].generate_summary.return_value = None
        mock_services["template_service"].render_email.return_value = EmailContent(
            subject="Execution Completed ✅",
            html="<html>Success no AI</html>",
        )
        mock_services["email_service"].send_email.return_value = True
        mock_services["attachment_service"].generate_attachments.return_value = []

        response = await notification_service.process_notification("TM-1001")

        assert response.success is True
        assert response.execution_id == "TM-1001"

        mock_services["gemini_service"].generate_summary.assert_called_once_with(sample_summary)
        mock_services["template_service"].render_email.assert_called_once_with(sample_summary, None)

    @pytest.mark.asyncio
    async def test_process_notification_failure(
        self,
        notification_service: NotificationService,
        mock_services,
        sample_summary,
    ):
        """Test processing where email delivery fails."""
        sample_summary.execution_status = "FAILED"
        mock_services["execution_service"].get_execution.return_value = sample_summary
        mock_services["gemini_service"].generate_summary.return_value = None
        mock_services["template_service"].render_email.return_value = EmailContent(
            subject="Execution Failed ❌",
            html="<html>Failed</html>",
        )
        mock_services["email_service"].send_email.return_value = False
        mock_services["attachment_service"].generate_attachments.return_value = []

        response = await notification_service.process_notification("TM-1001")

        assert response.success is False
        assert response.execution_id == "TM-1001"
