"""
Attachment Exception Definitions
================================

This module defines the custom exceptions raised during report generation,
compilation, and temporary storage management.
"""


class AttachmentException(Exception):
    """Base exception for all attachment-related errors."""

    pass


class AttachmentGenerationError(AttachmentException):
    """Raised when an attachment fails to generate.

    Attributes:
        attachment_type: Type of attachment that failed.
        detail: Error detail message.
    """

    def __init__(self, attachment_type: str, detail: str) -> None:
        self.attachment_type = attachment_type
        self.detail = detail
        super().__init__(f"Attachment generation error ({attachment_type}): {detail}")


class AttachmentStorageError(AttachmentException):
    """Raised when writing an attachment to disk or temporary storage fails."""

    pass


class UnsupportedAttachmentTypeError(AttachmentException):
    """Raised when an unrecognized attachment type is requested."""

    pass
