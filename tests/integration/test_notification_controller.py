"""
Integration Tests — Notification Controller
============================================

End-to-end integration tests for the notification endpoints.
"""

from uuid import uuid4

import pytest
from httpx import AsyncClient

from app.controllers.notification_controller import get_notification_service
from app.schemas.notification_schema import NotificationExecutionResponse


class TestNotificationController:
    """Integration test suite for the Notification Controller."""

    @pytest.fixture(autouse=True)
    def setup_mocks(self, app):
        """Mock the NotificationService and configure dependency overrides."""
        self.mock_service = MagicMockNotificationService()
        app.dependency_overrides[get_notification_service] = lambda: self.mock_service
        yield
        app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_health_check(self, client: AsyncClient):
        """Test health check endpoints return 200 OK."""
        response = await client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"

        v1_response = await client.get("/api/v1/health")
        assert v1_response.status_code == 200
        assert v1_response.json()["status"] == "healthy"

    @pytest.mark.asyncio
    async def test_trigger_execution_notification_success(self, client: AsyncClient):
        """Test successful execution notification trigger."""
        payload = {"executionId": "TM-1001"}
        response = await client.post(
            "/api/v1/notifications",
            json=payload,
        )
        assert response.status_code == 202
        data = response.json()
        assert data["success"] is True
        assert data["executionId"] == "TM-1001"
        assert "requestId" in data




# ── Mock Classes ──────────────────────────────────────────────────────


class MagicMockNotificationService:
    """Mock NotificationService for integration test boundary."""

    async def process_notification(self, execution_id: str, request=None):
        return NotificationExecutionResponse(
            success=True,
            requestId=str(uuid4()),
            executionId=execution_id,
        )


