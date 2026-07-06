"""
Unit Tests — GeminiService
===========================

Tests for the Gemini AI summary generation service.
"""

from unittest.mock import MagicMock, patch

import pytest

from app.config.settings import Settings
from app.models.execution import (
    ExecutionDetails,
    ExecutionSummary,
    Recipient,
    ReportLinks,
    TestSummary,
)
from app.services.gemini_service import GeminiService


class TestGeminiService:
    """Test suite for GeminiService."""

    @pytest.fixture
    def sample_summary(self) -> ExecutionSummary:
        """Provide a sample ExecutionSummary."""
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

    @pytest.mark.asyncio
    async def test_generate_summary_disabled_when_no_api_key(self, sample_summary):
        """Test that generate_summary returns None if API key is not configured."""
        settings = Settings(gemini_api_key="")
        service = GeminiService(settings=settings)

        summary = await service.generate_summary(sample_summary)
        assert summary is None

    @pytest.mark.asyncio
    @patch("app.services.gemini_service.genai.Client")
    async def test_generate_summary_success(self, mock_client_class, sample_summary):
        """Test successful AI summary generation."""
        mock_client = MagicMock()
        mock_client_class.return_value = mock_client

        mock_response = MagicMock()
        mock_response.text = "This is a successful AI generated summary of test execution."
        mock_client.models.generate_content.return_value = mock_response

        settings = Settings(
            gemini_api_key="test-api-key", gemini_model="gemini-2.0-flash"
        )
        service = GeminiService(settings=settings)

        summary = await service.generate_summary(sample_summary)

        assert (
            summary
            == "This is a successful AI generated summary of test execution."
        )
        mock_client_class.assert_called_once_with(api_key="test-api-key")
        mock_client.models.generate_content.assert_called_once()
        _, kwargs = mock_client.models.generate_content.call_args
        assert kwargs["model"] == "gemini-2.0-flash"
        assert "TestMate UI" in kwargs["contents"]

    @pytest.mark.asyncio
    @patch("app.services.gemini_service.genai.Client")
    async def test_generate_summary_empty_response(
        self, mock_client_class, sample_summary
    ):
        """Test that empty/blank responses return None."""
        mock_client = MagicMock()
        mock_client_class.return_value = mock_client

        mock_response = MagicMock()
        mock_response.text = "   "
        mock_client.models.generate_content.return_value = mock_response

        settings = Settings(gemini_api_key="test-api-key")
        service = GeminiService(settings=settings)

        summary = await service.generate_summary(sample_summary)
        assert summary is None

    @pytest.mark.asyncio
    @patch("app.services.gemini_service.genai.Client")
    async def test_generate_summary_exception_returns_none(
        self, mock_client_class, sample_summary
    ):
        """Test that exceptions during call are caught and return None."""
        mock_client = MagicMock()
        mock_client_class.return_value = mock_client
        mock_client.models.generate_content.side_effect = Exception("API Error")

        settings = Settings(gemini_api_key="test-api-key")
        service = GeminiService(settings=settings)

        summary = await service.generate_summary(sample_summary)
        assert summary is None
