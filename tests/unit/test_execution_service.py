"""
Unit Tests — ExecutionService
==============================

Tests for the execution data retrieval and mapping service.
"""

from unittest.mock import AsyncMock

import pytest

from app.clients.backend_client import IBackendClient
from app.models.execution import (
    ExecutionDetails,
    ExecutionSummary,
    Recipient,
    ReportLinks,
    TestSummary,
)
from app.services.execution_service import ExecutionNotFoundError, ExecutionService


class TestExecutionService:
    """Test suite for ExecutionService."""

    @pytest.fixture
    def mock_backend_client(self) -> AsyncMock:
        """Create a mocked IBackendClient."""
        return AsyncMock(spec=IBackendClient)

    @pytest.fixture
    def execution_service(self, mock_backend_client) -> ExecutionService:
        """Create an ExecutionService configured with the mock client."""
        return ExecutionService(backend_client=mock_backend_client)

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
    async def test_get_execution_success(
        self,
        execution_service: ExecutionService,
        mock_backend_client,
        sample_summary,
    ):
        """Test successful execution retrieval and enrichment."""
        mock_backend_client.get_execution_summary.return_value = sample_summary

        summary = await execution_service.get_execution("TM-1001")

        assert isinstance(summary, ExecutionSummary)
        assert summary.execution_id == "TM-1001"
        assert summary.project_name == "TestMate UI"
        mock_backend_client.get_execution_summary.assert_called_once_with("TM-1001")

    @pytest.mark.asyncio
    async def test_get_execution_not_found(
        self,
        execution_service: ExecutionService,
        mock_backend_client,
    ):
        """Test that missing execution ID throws ExecutionNotFoundError."""
        mock_backend_client.get_execution_summary.side_effect = Exception("Not Found")

        with pytest.raises(ExecutionNotFoundError):
            await execution_service.get_execution("TM-INVALID")
