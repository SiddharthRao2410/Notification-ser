"""
Unit Tests — EmailService
=========================

Tests for the SMTP email delivery service.
"""

from unittest.mock import AsyncMock

import pytest

from app.providers.email_provider import EmailProvider
from app.services.email_service import EmailDeliveryError, EmailService


class TestEmailService:
    """Test suite for EmailService."""

    @pytest.fixture
    def mock_provider(self) -> AsyncMock:
        """Create a mock EmailProvider."""
        return AsyncMock(spec=EmailProvider)

    @pytest.fixture
    def email_service(self, mock_provider, test_settings) -> EmailService:
        """Create an EmailService configured with the mock provider."""
        return EmailService(provider=mock_provider, settings=test_settings)

    @pytest.mark.asyncio
    async def test_send_email_success(self, email_service: EmailService, mock_provider):
        """Test successful email delivery delegation."""
        mock_provider.send.return_value = True

        result = await email_service.send_email(
            to_email="test@example.com",
            to_name="Test User",
            subject="Test Subject",
            html_body="<p>Test body</p>",
        )

        assert result is True
        mock_provider.send.assert_called_once_with(
            to_email="test@example.com",
            subject="Test Subject",
            html_content="<p>Test body</p>",
            text_content=None,
            attachments=None,
        )

    @pytest.mark.asyncio
    async def test_send_email_failure(self, email_service: EmailService, mock_provider):
        """Test that failure to send propagates EmailDeliveryError."""
        mock_provider.send.side_effect = Exception("SMTP server unavailable")

        with pytest.raises(EmailDeliveryError):
            await email_service.send_email(
                to_email="test@example.com",
                to_name="Test User",
                subject="Test Subject",
                html_body="<p>Test body</p>",
            )

    @pytest.mark.asyncio
    async def test_send_bulk_email(self, email_service: EmailService, mock_provider):
        """Test sending bulk emails to multiple recipients."""
        mock_provider.send.return_value = True

        recipients = [
            {"email": "a@test.com", "name": "A"},
            {"email": "b@test.com", "name": "B"},
        ]
        results = await email_service.send_bulk_email(
            recipients=recipients,
            subject="Bulk Test",
            html_body="<p>Bulk body</p>",
        )

        assert results["a@test.com"] is True
        assert results["b@test.com"] is True
        assert mock_provider.send.call_count == 2

    @pytest.mark.asyncio
    async def test_verify_smtp_connection(self, email_service: EmailService):
        """Test SMTP connection verification method."""
        # Provider mock verification works by returning True
        assert await email_service.verify_smtp_connection() is True
