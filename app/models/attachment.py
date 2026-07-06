"""
Attachment Model
================

Domain model representing an email attachment.

Attachments may include test execution reports (PDF, CSV), screenshots
of failed tests, log files, or any other file that should accompany
the notification email.
"""

from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class AttachmentType(StrEnum):
    """Supported attachment file types.

    Attributes:
        PDF: PDF report document.
        CSV: CSV data export.
        HTML: HTML report file.
        PNG: PNG screenshot image.
        LOG: Plain-text log file.
    """

    PDF = "PDF"
    CSV = "CSV"
    HTML = "HTML"
    PNG = "PNG"
    LOG = "LOG"


class Attachment(BaseModel):
    """Domain model for an email attachment.

    Attributes:
        id: Unique identifier of the attachment.
        notification_id: ID of the notification this attachment belongs to.
        filename: Original filename of the attachment.
        file_type: Type/format of the attachment.
        mime_type: MIME type string (e.g., application/pdf).
        file_size_bytes: Size of the file in bytes.
        file_path: Local or remote path to the attachment file.
        content_base64: Base64-encoded file content (for inline attachments).
        description: Optional human-readable description.
    """

    id: UUID = Field(
        default_factory=uuid4,
        description="Unique identifier of the attachment",
    )
    notification_id: UUID | None = Field(
        default=None,
        description="ID of the parent notification",
    )
    filename: str = Field(
        ...,
        description="Original filename",
        min_length=1,
        max_length=255,
    )
    file_type: AttachmentType = Field(
        ...,
        description="Type of the attachment",
    )
    mime_type: str = Field(
        ...,
        description="MIME type string",
        max_length=127,
    )
    file_size_bytes: int | None = Field(
        default=None,
        description="File size in bytes",
        ge=0,
    )
    file_path: str | None = Field(
        default=None,
        description="Path to the attachment file",
    )
    content_base64: str | None = Field(
        default=None,
        description="Base64-encoded file content for inline attachments",
    )
    description: str | None = Field(
        default=None,
        description="Human-readable description of the attachment",
        max_length=500,
    )

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": "b2c3d4e5-f6a7-8901-bcde-f12345678901",
                "filename": "execution_report.pdf",
                "file_type": "PDF",
                "mime_type": "application/pdf",
                "file_size_bytes": 245760,
                "description": "Detailed test execution report",
            }
        },
    }
