"""
Application Settings
====================

Centralized configuration for the TestMate Notification Service.

All configuration is loaded from environment variables with sensible defaults.
Uses Pydantic Settings for validation, type coercion, and documentation.

Environment Variables:
    SERVICE_NAME               : Display name of the service.
    SERVICE_VERSION            : Semantic version string.
    APP_ENV                    : Deployment environment (development, staging, production).
    APP_DEBUG                  : Enable debug mode (True/False).
    APP_HOST                   : Host to bind the server to.
    APP_PORT                   : Port to bind the server to.
    BACKEND_BASE_URL           : Base URL of the TestMate backend API.
    BACKEND_TOKEN              : Token for authenticating with the backend API.
    BACKEND_REQUEST_TIMEOUT    : Timeout in seconds for backend API requests.
    BACKEND_RETRY_COUNT        : Maximum retry attempts when BackendClient calls TestMate Backend.
    GEMINI_API_KEY             : Google Gemini API key for AI summary generation.
    GEMINI_MODEL               : Gemini model to use for summary generation.
    GEMINI_ENABLED             : Allow disabling Gemini without changing code.
    GEMINI_TIMEOUT             : HTTP timeout while communicating with Gemini.
    SMTP_HOST                  : SMTP server hostname.
    SMTP_PORT                  : SMTP server port.
    SMTP_USERNAME              : SMTP authentication username.
    SMTP_PASSWORD              : SMTP authentication password.
    SMTP_USE_TLS               : Enable TLS for SMTP connections.
    SMTP_FROM                  : Default sender email address.
    SMTP_FROM_NAME             : Default sender display name.
    SMTP_TIMEOUT               : SMTP network timeout.
    TEMP_DIRECTORY             : Temporary storage for downloaded reports and screenshots.
    MAX_ATTACHMENT_SIZE_MB     : Max attachment size allowed before switching to links.
    EMAIL_ENABLED              : Disable email sending during local development.
    RETRY_COUNT                : Number of retries for failed notification delivery.
    NOTIFICATION_RETRY_DELAY   : Delay in seconds between retries.
    LOGO_URL                   : URL to the company logo for email branding.
    DASHBOARD_BASE_URL         : Base URL for the TestMate dashboard.
    COMPANY_NAME               : Name of the company.
    COMPANY_WEBSITE            : Website URL of the company.
    SUPPORT_EMAIL              : Support contact email address.
    SUPPORT_URL                : Support help URL.
    PRIVACY_POLICY_URL         : Privacy policy link.
    TERMS_URL                  : Terms of service link.
    LOG_LEVEL                  : Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL).
    LOG_FORMAT                 : Log output format (json, text).
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables.

    Supports custom validation aliases to match requested env vars,
    while maintaining compatibility with earlier property names.
    """

    # ── Application ──────────────────────────────────────────────────
    service_name: str = Field(
        default="TestMate Notification Service",
        description="Human-readable service name",
        validation_alias="SERVICE_NAME",
    )
    service_version: str = Field(
        default="0.1.0",
        description="Semantic version of the service",
        validation_alias="SERVICE_VERSION",
    )
    app_env: Literal["development", "staging", "production"] = Field(
        default="development",
        description="Current deployment environment",
        validation_alias="APP_ENV",
    )
    app_debug: bool = Field(
        default=False,
        description="Enable debug mode",
        validation_alias="APP_DEBUG",
    )
    app_host: str = Field(
        default="0.0.0.0",  # noqa: S104
        description="Network host to bind to",
        validation_alias="APP_HOST",
    )
    app_port: int = Field(
        default=8000,
        description="Network port to bind to",
        validation_alias="APP_PORT",
    )

    # ── Backend API ──────────────────────────────────────────────────
    backend_base_url: str = Field(
        default="http://localhost:3000",
        description="TestMate backend API base URL",
        validation_alias="BACKEND_BASE_URL",
    )
    backend_token: str = Field(
        default="",
        description="Bearer token for backend API authentication",
        validation_alias="BACKEND_TOKEN",
    )
    backend_request_timeout: int = Field(
        default=30,
        description="Timeout in seconds for backend API requests",
        validation_alias="BACKEND_REQUEST_TIMEOUT",
    )
    backend_retry_count: int = Field(
        default=3,
        description="Maximum retry attempts when BackendClient calls TestMate Backend",
        validation_alias="BACKEND_RETRY_COUNT",
    )

    # ── Gemini AI ────────────────────────────────────────────────────
    gemini_api_key: str = Field(
        default="",
        description="Google Gemini API key for AI summary generation",
        validation_alias="GEMINI_API_KEY",
    )
    gemini_model: str = Field(
        default="gemini-2.0-flash",
        description="Gemini model to use for summary generation",
        validation_alias="GEMINI_MODEL",
    )
    gemini_enabled: bool = Field(
        default=True,
        description="Allow disabling Gemini without changing code",
        validation_alias="GEMINI_ENABLED",
    )
    gemini_timeout: int = Field(
        default=30,
        description="HTTP timeout while communicating with Gemini",
        validation_alias="GEMINI_TIMEOUT",
    )

    # ── SMTP ─────────────────────────────────────────────────────────
    smtp_host: str = Field(
        default="smtp.gmail.com",
        description="SMTP server hostname",
        validation_alias="SMTP_HOST",
    )
    smtp_port: int = Field(
        default=587,
        description="SMTP server port",
        validation_alias="SMTP_PORT",
    )
    smtp_username: str = Field(
        default="",
        description="SMTP authentication username",
        validation_alias="SMTP_USERNAME",
    )
    smtp_password: str = Field(
        default="",
        description="SMTP authentication password",
        validation_alias="SMTP_PASSWORD",
    )
    smtp_use_tls: bool = Field(
        default=True,
        description="Use TLS for SMTP connections",
        validation_alias="SMTP_USE_TLS",
    )
    smtp_from: str = Field(
        default="notifications@testmate.ai",
        description="Default sender email address",
        validation_alias="SMTP_FROM",
    )
    smtp_from_name: str = Field(
        default="TestMate",
        description="Default sender display name",
        validation_alias="SMTP_FROM_NAME",
    )
    smtp_timeout: int = Field(
        default=30,
        description="SMTP network timeout",
        validation_alias="SMTP_TIMEOUT",
    )

    # ── Attachments ──────────────────────────────────────────────────
    temp_directory: str = Field(
        default="temp",
        description="Temporary storage for downloaded reports and screenshots",
        validation_alias="TEMP_DIRECTORY",
    )
    max_attachment_size_mb: int = Field(
        default=25,
        description="Maximum attachment size allowed before switching to download links",
        validation_alias="MAX_ATTACHMENT_SIZE_MB",
    )

    # ── Email ─────────────────────────────────────────────────────────
    email_enabled: bool = Field(
        default=True,
        description="Disable email sending during local development while allowing execution",
        validation_alias="EMAIL_ENABLED",
    )

    # ── Notification Delivery ────────────────────────────────────────
    retry_count: int = Field(
        default=3,
        description="Max retries for failed notification delivery",
        validation_alias="RETRY_COUNT",
    )
    notification_retry_delay: int = Field(
        default=5,
        description="Delay in seconds between delivery retries",
        validation_alias="NOTIFICATION_RETRY_DELAY",
    )

    # ── Branding ─────────────────────────────────────────────────────
    logo_url: str = Field(
        default="https://testmate.ai/logo.png",
        description="URL to the company logo for email templates",
        validation_alias="LOGO_URL",
    )
    dashboard_base_url: str = Field(
        default="https://app.testmate.ai",
        description="Base URL for the TestMate web dashboard",
        validation_alias="DASHBOARD_BASE_URL",
    )
    company_name: str = Field(
        default="TestMate",
        description="Name of the company",
        validation_alias="COMPANY_NAME",
    )
    company_website: str = Field(
        default="https://testmate.ai",
        description="Website URL of the company",
        validation_alias="COMPANY_WEBSITE",
    )
    support_email: str = Field(
        default="support@testmate.ai",
        description="Support email address",
        validation_alias="SUPPORT_EMAIL",
    )
    support_url: str = Field(
        default="https://testmate.ai/support",
        description="Support URL link",
        validation_alias="SUPPORT_URL",
    )
    privacy_policy_url: str = Field(
        default="https://testmate.ai/privacy",
        description="Privacy policy URL link",
        validation_alias="PRIVACY_POLICY_URL",
    )
    terms_url: str = Field(
        default="https://testmate.ai/terms",
        description="Terms of service URL link",
        validation_alias="TERMS_URL",
    )

    # ── Logging ──────────────────────────────────────────────────────
    log_level: str = Field(
        default="INFO",
        description="Application log level",
        validation_alias="LOG_LEVEL",
    )
    log_format: Literal["json", "text"] = Field(
        default="json",
        description="Log output format",
        validation_alias="LOG_FORMAT",
    )

    # ── Compatibility Properties ─────────────────────────────────────
    @property
    def app_name(self) -> str:
        return self.service_name

    @property
    def app_version(self) -> str:
        return self.service_version

    @property
    def backend_bearer_token(self) -> str:
        return self.backend_token

    @property
    def smtp_from_email(self) -> str:
        return self.smtp_from

    @property
    def company_logo_url(self) -> str:
        return self.logo_url

    @property
    def notification_retry_count(self) -> int:
        return self.retry_count

    # ── Validators ───────────────────────────────────────────────────
    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate and normalize the log level string."""
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        normalized = v.upper()
        if normalized not in allowed:
            raise ValueError(
                f"Invalid log level '{v}'. Must be one of: {', '.join(sorted(allowed))}"
            )
        return normalized

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
        "extra": "ignore",
        "populate_by_name": True,
    }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached singleton instance of application settings."""
    return Settings()
