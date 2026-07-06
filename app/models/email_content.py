"""
Email Content Model
===================

Simple data container returned by TemplateService after rendering.
"""

from pydantic import BaseModel


class EmailContent(BaseModel):
    """Rendered email content ready for dispatch.

    Attributes:
        subject: The email subject line.
        html: The fully rendered HTML body.
    """

    subject: str
    html: str
