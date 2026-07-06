"""
User Model
==========

Domain model representing a TestMate platform user.

The User model captures essential user information needed for
notification delivery, including contact details and notification
preferences.
"""

from uuid import UUID, uuid4

from pydantic import BaseModel, EmailStr, Field


class User(BaseModel):
    """Domain model for a TestMate user.

    Attributes:
        id: Unique identifier of the user.
        email: User's email address (primary notification target).
        full_name: Full display name of the user.
        first_name: First name for personalized greetings.
        last_name: Last name of the user.
        role: User's role in the platform (e.g., admin, tester, viewer).
        avatar_url: URL to the user's profile avatar.
        notification_enabled: Whether the user has notifications enabled.
        timezone: User's preferred timezone (IANA format).
    """

    id: UUID = Field(
        default_factory=uuid4,
        description="Unique identifier of the user",
    )
    email: EmailStr = Field(
        ...,
        description="User's email address",
    )
    full_name: str = Field(
        ...,
        description="Full display name",
        min_length=1,
        max_length=255,
    )
    first_name: str | None = Field(
        default=None,
        description="First name for personalized greetings",
        max_length=127,
    )
    last_name: str | None = Field(
        default=None,
        description="Last name of the user",
        max_length=127,
    )
    role: str | None = Field(
        default=None,
        description="User's platform role",
        max_length=50,
    )
    avatar_url: str | None = Field(
        default=None,
        description="URL to the user's profile avatar",
    )
    notification_enabled: bool = Field(
        default=True,
        description="Whether the user has notifications enabled",
    )
    timezone: str = Field(
        default="UTC",
        description="User's preferred timezone (IANA format)",
        max_length=50,
    )

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": "d4e5f6a7-b8c9-0123-def0-1234567890ab",
                "email": "john.doe@testmate.ai",
                "full_name": "John Doe",
                "first_name": "John",
                "last_name": "Doe",
                "role": "admin",
                "notification_enabled": True,
                "timezone": "America/New_York",
            }
        },
    }
