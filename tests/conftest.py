"""
Test Configuration and Shared Fixtures
======================================

Provides shared pytest fixtures, test client configuration,
and mock objects used across the test suite.

Fixtures:
    - app: FastAPI test application instance.
    - client: httpx AsyncClient for testing API endpoints.
    - settings: Test settings with overridden values.
    - mock_backend_client: Mocked BackendClient.
    - mock_email_service: Mocked EmailService.
    - sample_execution: Sample Execution model for testing.
    - sample_notification: Sample Notification model for testing.
    - sample_failure_summaries: Sample failure summary list.
"""

from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.config.settings import Settings
from app.main import create_app
from app.models.execution import Execution, ExecutionStatus
from app.models.failure_summary import FailureSeverity, FailureSummary
from app.models.notification import Notification, NotificationChannel, NotificationStatus
from app.models.user import User

# ── Application Fixtures ─────────────────────────────────────────────


@pytest.fixture(scope="session")
def test_settings() -> Settings:
    """Provide test-specific application settings.

    Returns:
        A ``Settings`` instance with test-appropriate values.

    TODO:
        - Add any test-specific setting overrides.
    """
    return Settings(
        app_env="development",
        app_debug=True,
        backend_base_url="http://testbackend:3000",
        backend_bearer_token="test-bearer-token",  # noqa: S106
        smtp_host="localhost",
        smtp_port=1025,
        smtp_username="test",
        smtp_password="test",  # noqa: S106
        smtp_use_tls=False,
        smtp_from_email="test@testmate.ai",
        log_level="DEBUG",
        log_format="text",
    )


@pytest.fixture(scope="session")
def app():
    """Provide a FastAPI test application instance.

    Returns:
        A configured ``FastAPI`` application for testing.
    """
    return create_app()


@pytest_asyncio.fixture
async def client(app) -> AsyncGenerator[AsyncClient, None]:
    """Provide an async HTTP client for testing API endpoints.

    Args:
        app: The FastAPI test application.

    Yields:
        An ``AsyncClient`` configured to send requests to the test app.
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# ── Domain Model Fixtures ───────────────────────────────────────────


@pytest.fixture
def sample_execution_id() -> UUID:
    """Provide a consistent execution UUID for testing.

    Returns:
        A fixed UUID for deterministic testing.
    """
    return UUID("550e8400-e29b-41d4-a716-446655440000")


@pytest.fixture
def sample_execution(sample_execution_id: UUID) -> Execution:
    """Provide a sample Execution domain model.

    Args:
        sample_execution_id: The fixed execution UUID.

    Returns:
        A populated ``Execution`` instance for testing.

    TODO:
        - Add more fixture variants for different statuses.
    """
    return Execution(
        id=sample_execution_id,
        project_id=UUID("660e8400-e29b-41d4-a716-446655440001"),
        project_name="TestMate Web Application",
        brd_id=UUID("770e8400-e29b-41d4-a716-446655440002"),
        brd_name="User Authentication Flow BRD",
        status=ExecutionStatus.COMPLETED,
        total_test_cases=42,
        passed=40,
        failed=2,
        skipped=0,
        duration_seconds=325.7,
        started_at=datetime(2025, 1, 15, 10, 0, 0, tzinfo=UTC),
        completed_at=datetime(2025, 1, 15, 10, 5, 26, tzinfo=UTC),
        triggered_by="john@testmate.ai",
        environment="staging",
        browser="chromium",
        dashboard_url="https://app.testmate.ai/executions/550e8400",
        notification_recipients=["john@testmate.ai", "jane@testmate.ai"],
    )


@pytest.fixture
def sample_notification(sample_execution_id: UUID) -> Notification:
    """Provide a sample Notification domain model.

    Args:
        sample_execution_id: The associated execution UUID.

    Returns:
        A populated ``Notification`` instance for testing.
    """
    return Notification(
        id=uuid4(),
        execution_id=sample_execution_id,
        channel=NotificationChannel.EMAIL,
        status=NotificationStatus.PENDING,
        recipient_email="john@testmate.ai",
        recipient_name="John Doe",
        subject="TestMate: Execution Completed ✓ — TestMate Web Application",
        template_name="success.html",
    )


@pytest.fixture
def sample_failure_summaries(sample_execution_id: UUID) -> list[FailureSummary]:
    """Provide sample failure summaries for testing.

    Args:
        sample_execution_id: The parent execution UUID.

    Returns:
        A list of ``FailureSummary`` instances for testing.
    """
    return [
        FailureSummary(
            id=uuid4(),
            execution_id=sample_execution_id,
            test_case_name="test_user_login_with_valid_credentials",
            module_name="Authentication",
            error_message="Expected element '#dashboard' to be visible within 5000ms",
            severity=FailureSeverity.HIGH,
            step_number=3,
            duration_seconds=5.2,
        ),
        FailureSummary(
            id=uuid4(),
            execution_id=sample_execution_id,
            test_case_name="test_password_reset_email_sent",
            module_name="Authentication",
            error_message="SMTP connection refused on port 587",
            severity=FailureSeverity.MEDIUM,
            step_number=5,
            duration_seconds=10.1,
        ),
    ]


@pytest.fixture
def sample_user() -> User:
    """Provide a sample User domain model.

    Returns:
        A populated ``User`` instance for testing.
    """
    return User(
        id=uuid4(),
        email="john.doe@testmate.ai",
        full_name="John Doe",
        first_name="John",
        last_name="Doe",
        role="admin",
        notification_enabled=True,
        timezone="America/New_York",
    )
