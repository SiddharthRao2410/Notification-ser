"""
Email Provider
==============

Defines abstract base and concrete implementations for sending emails.
"""

import asyncio
import smtplib
from abc import ABC, abstractmethod
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from app.config.settings import Settings, get_settings
from app.exceptions.email_exception import EmailDeliveryError
from app.models.attachment import Attachment
from app.utils.logger import get_logger

logger = get_logger(__name__)


class EmailProvider(ABC):
    """Abstract Base Class for email delivery providers."""

    @abstractmethod
    async def send(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: str | None = None,
        attachments: list[Attachment] | None = None,
        cc: list[str] | None = None,
        bcc: list[str] | None = None,
        reply_to: str | None = None,
    ) -> bool:
        """Send an email notification.

        Returns:
            True if the email was sent successfully.

        Raises:
            EmailDeliveryError: If sending fails.
        """
        ...


class SMTPProvider(EmailProvider):
    """Concrete implementation of EmailProvider using smtplib."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()

    def _build_message(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: str | None = None,
        attachments: list[Attachment] | None = None,
        cc: list[str] | None = None,
        reply_to: str | None = None,
    ) -> MIMEMultipart:
        """Construct a MIME multipart message."""
        msg = MIMEMultipart("mixed")
        msg["Subject"] = subject
        msg["From"] = f"{self._settings.smtp_from_name} <{self._settings.smtp_from}>"
        msg["To"] = to_email

        if cc:
            msg["Cc"] = ", ".join(cc)
        if reply_to:
            msg["Reply-To"] = reply_to

        # Create alternative structure for text/html compatibility
        msg_alt = MIMEMultipart("alternative")
        msg.attach(msg_alt)

        if text_content:
            msg_alt.attach(MIMEText(text_content, "plain", "utf-8"))
        msg_alt.attach(MIMEText(html_content, "html", "utf-8"))

        # Process attachments
        if attachments:
            for attachment in attachments:
                if attachment.file_path:
                    filepath = Path(attachment.file_path)
                    if filepath.exists() and filepath.is_file():
                        part = MIMEBase("application", "octet-stream")
                        with filepath.open("rb") as f:
                            part.set_payload(f.read())
                        encoders.encode_base64(part)
                        part.add_header(
                            "Content-Disposition",
                            f"attachment; filename={attachment.filename}",
                        )
                        msg.attach(part)
                    else:
                        logger.error("Attachment file path not found", path=attachment.file_path)

        return msg

    def _send_sync(self, msg: MIMEMultipart, recipients: list[str]) -> bool:
        """Synchronously execute smtplib connection and dispatch."""
        smtp_class = smtplib.SMTP_SSL if self._settings.smtp_port == 465 else smtplib.SMTP
        logger.debug(
            "Connecting to SMTP server",
            host=self._settings.smtp_host,
            port=self._settings.smtp_port,
            use_ssl=self._settings.smtp_port == 465,
        )

        try:
            with smtp_class(
                self._settings.smtp_host,
                self._settings.smtp_port,
                timeout=10,
            ) as server:
                if smtp_class == smtplib.SMTP and self._settings.smtp_use_tls:
                    server.starttls()

                if self._settings.smtp_username and self._settings.smtp_password:
                    server.login(
                        self._settings.smtp_username,
                        self._settings.smtp_password,
                    )

                server.sendmail(self._settings.smtp_from, recipients, msg.as_string())
                logger.info("SMTP email successfully sent", recipient=recipients[0])
                return True
        except Exception as e:
            logger.error("SMTP delivery failed", error=str(e))
            raise EmailDeliveryError(recipients[0] if recipients else "unknown", str(e)) from e

    async def send(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: str | None = None,
        attachments: list[Attachment] | None = None,
        cc: list[str] | None = None,
        bcc: list[str] | None = None,
        reply_to: str | None = None,
    ) -> bool:
        """Send an email using standard SMTP. Runs blocking task in an executor."""
        recipients = [to_email]
        if cc:
            recipients.extend(cc)
        if bcc:
            recipients.extend(bcc)

        msg = self._build_message(
            to_email=to_email,
            subject=subject,
            html_content=html_content,
            text_content=text_content,
            attachments=attachments,
            cc=cc,
            reply_to=reply_to,
        )

        return await asyncio.to_thread(self._send_sync, msg, recipients)
