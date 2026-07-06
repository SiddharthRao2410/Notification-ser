"""
Unit Tests — AttachmentService
==============================

Tests for the attachment service logic.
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
from app.services.attachment_service import AttachmentService, EmailAttachment


class TestAttachmentService:
    """Test suite for AttachmentService."""

    @pytest.fixture
    def test_settings(self) -> Settings:
        return Settings(
            backend_base_url="http://testbackend:3000",
            backend_token="test-bearer-token",  # noqa: S106
            backend_retry_count=2,
            max_attachment_size_mb=10,
            temp_directory="temp_test",
        )

    @pytest.fixture
    def attachment_service(self, test_settings) -> AttachmentService:
        return AttachmentService(settings=test_settings)

    @pytest.fixture
    def sample_summary(self) -> ExecutionSummary:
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
                report_url="https://app.testmate.ai/reports/TM-1001.pdf",
                logs_url="https://app.testmate.ai/logs/TM-1001.zip",
                screenshots_url="https://app.testmate.ai/screenshots/TM-1001.zip",
            ),
            top_failures=[],
        )

    @pytest.mark.asyncio
    @patch("httpx.AsyncClient.head")
    @patch("httpx.AsyncClient.get")
    async def test_generate_attachments_success(
        self, mock_get, mock_head, attachment_service, sample_summary
    ):
        """Test successful attachment download flow."""
        # Mock HEAD requests returning 200 OK with safe types and small sizes
        mock_head_resp = MagicMock()
        mock_head_resp.status_code = 200
        mock_head_resp.headers = {
            "content-type": "application/pdf",
            "content-length": "100"
        }
        mock_head.return_value = mock_head_resp

        # Mock GET requests returning 200 OK with content
        mock_get_resp = MagicMock()
        mock_get_resp.status_code = 200
        mock_get_resp.content = b"PDF dummy content"
        mock_get_resp.headers = {"content-type": "application/pdf"}
        mock_get.return_value = mock_get_resp

        # Mock save attachment so we don't actually write to disk during testing
        with patch.object(attachment_service, "_save_attachment") as mock_save:
            attachments = await attachment_service.generate_attachments(sample_summary)

            assert len(attachments) == 3
            for att in attachments:
                assert isinstance(att, EmailAttachment)
                assert att.download_link_only is False

            assert mock_save.call_count == 3

    @pytest.mark.asyncio
    @patch("httpx.AsyncClient.head")
    @patch("httpx.AsyncClient.get")
    async def test_generate_attachments_unsafe_file(
        self, mock_get, mock_head, attachment_service, sample_summary
    ):
        """Test that unsafe extensions are skipped/ignored."""
        # Change screenshots_url to have an unsafe extension
        sample_summary.report.screenshots_url = "https://app.testmate.ai/screenshots/TM-1001.exe"

        mock_head_resp = MagicMock()
        mock_head_resp.status_code = 200
        mock_head_resp.headers = {
            "content-type": "application/pdf",
            "content-length": "100"
        }
        mock_head.return_value = mock_head_resp

        mock_get_resp = MagicMock()
        mock_get_resp.status_code = 200
        mock_get_resp.content = b"dummy content"
        mock_get_resp.headers = {"content-type": "application/pdf"}
        mock_get.return_value = mock_get_resp

        with patch.object(attachment_service, "_save_attachment"):
            attachments = await attachment_service.generate_attachments(sample_summary)
            # The unsafe target should be rejected before HEAD/GET, so it won't be in list
            # We had 3 targets: report (pdf), logs (zip), screenshots (exe). exe is rejected.
            assert len(attachments) == 2
            assert any(att.filename.endswith(".pdf") for att in attachments)
            assert any(att.filename.endswith(".zip") for att in attachments)
            assert not any(att.filename.endswith(".exe") for att in attachments)

    @pytest.mark.asyncio
    @patch("httpx.AsyncClient.head")
    @patch("httpx.AsyncClient.get")
    async def test_generate_attachments_large_file(
        self, mock_get, mock_head, attachment_service, sample_summary
    ):
        """Test that a large file results in download_link_only = True."""
        mock_head_resp = MagicMock()
        mock_head_resp.status_code = 200
        # Set content length to 20MB (limit is 10MB in test_settings)
        mock_head_resp.headers = {
            "content-type": "application/pdf",
            "content-length": str(20 * 1024 * 1024)
        }
        mock_head.return_value = mock_head_resp

        mock_get_resp = MagicMock()
        mock_get_resp.status_code = 200
        mock_get_resp.content = b"dummy"
        mock_get_resp.headers = {"content-type": "application/pdf"}
        mock_get.return_value = mock_get_resp

        attachments = await attachment_service.generate_attachments(sample_summary)
        assert len(attachments) == 3
        # Since HEAD reported large size, it should be download_link_only and NOT downloaded/saved
        for att in attachments:
            assert att.download_link_only is True
            assert att.file_path is None

    @pytest.mark.asyncio
    @patch("shutil.rmtree")
    async def test_cleanup(self, mock_rmtree, attachment_service):
        """Test temp directory and execution cleanup."""
        # Cleanup specific execution
        await attachment_service.cleanup_execution("TM-1001")
        mock_rmtree.assert_called_once()
