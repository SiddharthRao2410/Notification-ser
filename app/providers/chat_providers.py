"""
Chat and Mobile Providers
=========================

Interface-only definitions for messaging and notification channels.
Only Email is fully implemented in the current release.
"""

from app.utils.logger import get_logger

logger = get_logger(__name__)


class SlackProvider:
    """Interface-only provider for Slack integration."""

    async def send(self, channel: str, message: str) -> bool:
        """Send a message to a Slack channel (stub interface)."""
        logger.info(
            "Slack notification requested (Interface Only)",
            channel=channel,
            message_len=len(message),
        )
        # Stub implementation
        return True


class TeamsProvider:
    """Interface-only provider for Microsoft Teams integration."""

    async def send(self, webhook_url: str, message: str) -> bool:
        """Send a message to a Microsoft Teams channel (stub interface)."""
        logger.info(
            "Teams notification requested (Interface Only)",
            webhook_url=webhook_url,
            message_len=len(message),
        )
        # Stub implementation
        return True


class WhatsAppProvider:
    """Interface-only provider for WhatsApp integration."""

    async def send(self, phone_number: str, message: str) -> bool:
        """Send a message to a WhatsApp recipient (stub interface)."""
        logger.info(
            "WhatsApp notification requested (Interface Only)",
            phone_number=phone_number,
            message_len=len(message),
        )
        # Stub implementation
        return True


class SMSProvider:
    """Interface-only provider for SMS integration."""

    async def send(self, phone_number: str, message: str) -> bool:
        """Send an SMS to a phone number (stub interface)."""
        logger.info(
            "SMS notification requested (Interface Only)",
            phone_number=phone_number,
            message_len=len(message),
        )
        # Stub implementation
        return True
