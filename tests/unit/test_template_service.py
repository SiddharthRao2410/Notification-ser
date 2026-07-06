"""
Unit Tests — TemplateService
=============================

Tests for the Jinja2 template rendering service.
"""

import pytest

from app.models.execution import (
    ExecutionDetails,
    ExecutionSummary,
    Recipient,
    ReportLinks,
    TestSummary,
)
from app.services.template_service import TemplateService


class TestTemplateService:
    """Test suite for TemplateService."""

    @pytest.fixture
    def template_service(self, test_settings) -> TemplateService:
        """Create a TemplateService with test settings."""
        return TemplateService(settings=test_settings)

    @pytest.fixture
    def sample_summary(self) -> ExecutionSummary:
        """Provide a sample ExecutionSummary for templates."""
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
                passed=8,
                failed=2,
                skipped=0,
                pass_percentage=80.0,
            ),
            report=ReportLinks(
                dashboard_url="https://app.testmate.ai/executions/TM-1001",
                report_url="https://app.testmate.ai/reports/TM-1001",
                logs_url="https://app.testmate.ai/logs/TM-1001",
                screenshots_url="https://app.testmate.ai/screenshots/TM-1001",
            ),
            top_failures=[],
        )

    def test_render_completed_template_success(
        self,
        template_service: TemplateService,
        sample_summary: ExecutionSummary,
    ):
        """Test successful rendering of completed template."""
        email_content = template_service.render_email(
            sample_summary, "AI Summary Text Example"
        )

        assert email_content.subject == "Execution Completed ✅ — TestMate UI"
        # Verify boilerplate layouts and context variables exist
        assert "<html" in email_content.html
        assert "TestMate UI" in email_content.html
        assert "Execution Completed" in email_content.html
        assert "John Doe" in email_content.html
        assert "AI Summary Text Example" in email_content.html

    def test_render_failed_template_success(
        self,
        template_service: TemplateService,
        sample_summary: ExecutionSummary,
    ):
        """Test successful rendering of failed template."""
        sample_summary.execution_status = "FAILED"
        email_content = template_service.render_email(sample_summary)

        assert email_content.subject == "Execution Failed ❌ — TestMate UI"
        assert "<html" in email_content.html
        assert "Execution Failed" in email_content.html

    def test_render_cancelled_template_success(
        self,
        template_service: TemplateService,
        sample_summary: ExecutionSummary,
    ):
        """Test successful rendering of cancelled template."""
        sample_summary.execution_status = "CANCELLED"
        email_content = template_service.render_email(sample_summary)

        assert email_content.subject == "Execution Cancelled 🚫 — TestMate UI"
        assert "<html" in email_content.html
        assert "Execution Cancelled" in email_content.html

    def test_get_available_templates(self, template_service: TemplateService):
        """Test template files discovery."""
        templates = template_service.get_available_templates()
        assert len(templates) > 0
        assert "base.html" in templates
        assert "execution_completed.html" in templates
        assert "execution_failed.html" in templates
        assert "execution_cancelled.html" in templates
