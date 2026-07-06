"""
Template Service
================

Service responsible for rendering Jinja2 email templates.

TemplateService OWNS all presentation logic. It decides:
    - Which template to use
    - What the email subject should be
    - How to build the template context
    - How to render the final HTML

NotificationService should NEVER know template names or subject lines.
"""

import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, TemplateNotFound

from app.config.settings import Settings, get_settings
from app.constants.notification_constants import (
    NotificationSubject,
    NotificationTemplate,
)
from app.exceptions.notification_exception import TemplateRenderError
from app.models.email_content import EmailContent
from app.models.execution import ExecutionSummary
from app.utils.html_utils import html_to_text
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Path to the templates directory
TEMPLATES_DIR = Path(__file__).parent.parent / "templates"


# ── Jinja Template Filters ──────────────────────────────────────────────

def format_datetime(value: Any, fmt: str = "%Y-%m-%d %H:%M:%S") -> str:
    """Format a datetime string or object into a human-readable format."""
    if not value:
        return ""
    if isinstance(value, str):
        try:
            val_str = value
            if val_str.endswith("Z"):
                val_str = val_str[:-1] + "+00:00"
            dt = datetime.fromisoformat(val_str)
        except Exception:
            return value
    elif isinstance(value, datetime):
        dt = value
    else:
        return str(value)
    return dt.strftime(fmt)


def format_duration(seconds: Any) -> str:
    """Format a duration in seconds into a human-readable format like '5m 12s'."""
    if seconds is None:
        return "N/A"
    try:
        sec = float(seconds)
    except (ValueError, TypeError):
        return str(seconds)

    if sec < 0:
        return "0s"

    hours = int(sec // 3600)
    minutes = int((sec % 3600) // 60)
    secs = int(sec % 60)

    parts = []
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0 or hours > 0:
        parts.append(f"{minutes}m")
    parts.append(f"{secs}s")
    return " ".join(parts)


def percentage(value: Any, decimal_places: int = 1) -> str:
    """Format a float or integer value as a percentage string."""
    if value is None:
        return "0.0%"
    if isinstance(value, str) and "%" in value:
        return value
    try:
        val = float(value)
        return f"{val:.{decimal_places}f}%"
    except (ValueError, TypeError):
        return str(value)


def status_color(status: Any) -> str:
    """Return a color name or hex code for the given status."""
    if not status:
        return "grey"
    status_str = str(status).upper()
    if "COMPLETED" in status_str:
        return "green"
    if "FAILED" in status_str:
        return "red"
    if "CANCELLED" in status_str or "CANCELED" in status_str:
        return "orange"
    return "grey"


def truncate_filter(
    value: Any, length: int = 255, killwords: bool = False, end: str = "..."
) -> str:
    """Truncate a string to a given length, trying to preserve word boundaries."""
    if not value:
        return ""
    value_str = str(value)
    if len(value_str) <= length:
        return value_str
    if killwords:
        return value_str[:length - len(end)] + end

    truncated = value_str[:length - len(end)]
    r_index = truncated.rfind(" ")
    if r_index != -1:
        return truncated[:r_index] + end
    return truncated + end


# ── Template Service ──────────────────────────────────────────────────

class TemplateService:
    """Service for rendering Jinja2 email templates.

    Manages the Jinja2 template environment and provides a single
    entry point for rendering notification emails.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        """Initialize the TemplateService."""
        self._settings = settings or get_settings()
        self._env = Environment(
            loader=FileSystemLoader(str(TEMPLATES_DIR)),
            autoescape=True,
            trim_blocks=True,
            lstrip_blocks=True,
            keep_trailing_newline=True,
        )

        # Register template filters
        self._env.filters["format_datetime"] = format_datetime
        self._env.filters["format_duration"] = format_duration
        self._env.filters["percentage"] = percentage
        self._env.filters["status_color"] = status_color
        self._env.filters["truncate"] = truncate_filter

    def render_email(
        self,
        execution: ExecutionSummary,
        ai_summary: str | None = None,
    ) -> EmailContent:
        """Render a complete notification email for an execution.

        This is the ONLY public method. TemplateService owns:
            - Template selection based on execution status
            - Subject line construction
            - Context building
            - Jinja2 rendering

        Args:
            execution: The execution summary from the backend.
            ai_summary: Optional AI-generated summary text.

        Returns:
            EmailContent with subject, HTML body, and plain text body (if supported).
        """
        status = execution.execution_status.upper()

        template_name = self._select_template(status)
        subject = self._build_subject(status, execution.project_name)
        context = self._build_context(execution, ai_summary)

        logger.info(
            "Rendering email template",
            execution_id=execution.execution_id,
            template=template_name,
            status=status,
        )

        start_time = time.perf_counter()
        html = self._render_template(template_name, context)
        duration_ms = (time.perf_counter() - start_time) * 1000.0

        # Log render timing logs (template name, execution ID and render duration)
        logger.info(
            "Template render completed",
            template=template_name,
            execution_id=execution.execution_id,
            duration_ms=duration_ms,
        )

        # Generate fallback plain text from the rendered HTML
        text = html_to_text(html)

        kwargs: dict[str, Any] = {
            "subject": subject,
            "html": html,
        }
        if "text" in EmailContent.model_fields:
            kwargs["text"] = text

        return EmailContent(**kwargs)

    # ── Private Methods ──────────────────────────────────────────────

    def _select_template(self, status: str) -> str:
        """Select the template file based on execution status."""
        template_map = {
            "COMPLETED": NotificationTemplate.COMPLETED,
            "FAILED": NotificationTemplate.FAILED,
            "CANCELLED": NotificationTemplate.CANCELLED,
        }
        template = template_map.get(status)
        if template is None:
            logger.warning(
                "Unknown execution status. Defaulting to failed template",
                status=status,
            )
            return str(NotificationTemplate.FAILED.value)
        return str(template.value)

    def _build_subject(self, status: str, project_name: str) -> str:
        """Build the email subject line based on execution status."""
        status_upper = status.upper()
        if status_upper == "COMPLETED":
            return str(NotificationSubject.COMPLETED.value).format(project_name=project_name)
        if status_upper == "FAILED":
            return str(NotificationSubject.FAILED.value).format(project_name=project_name)
        if status_upper == "CANCELLED" or status_upper == "CANCELED":
            return str(NotificationSubject.CANCELLED.value).format(project_name=project_name)
        return f"ℹ️ Test Execution Update — {project_name}"

    def _build_context(
        self,
        execution: ExecutionSummary,
        ai_summary: str | None,
    ) -> dict[str, Any]:
        """Build the full template context from execution data."""
        # Determine status color and icon for requirement 7
        status_upper = execution.execution_status.upper()
        if status_upper == "COMPLETED":
            status_color_val = "Green"
            status_icon_val = "✅"
        elif status_upper == "FAILED":
            status_color_val = "Red"
            status_icon_val = "❌"
        elif status_upper == "CANCELLED" or status_upper == "CANCELED":
            status_color_val = "Orange"
            status_icon_val = "⚠️"
        else:
            status_color_val = "Grey"
            status_icon_val = "ℹ️"

        return {
            # Common branding (loaded from settings to avoid hardcoding)
            "company_name": self._settings.company_name,
            "company_logo_url": self._settings.logo_url,
            "logo": self._settings.logo_url,
            "dashboard_base_url": self._settings.dashboard_base_url,
            "app_name": self._settings.service_name,
            "current_year": str(datetime.now(UTC).year),
            "support_email": self._settings.support_email,
            "support_url": self._settings.support_url,
            "company_website": self._settings.company_website,
            "privacy_policy_url": self._settings.privacy_policy_url,
            "privacy_policy": self._settings.privacy_policy_url,
            "terms_url": self._settings.terms_url,
            "terms": self._settings.terms_url,

            # status_color and status_icon in context
            "status_color": status_color_val,
            "status_icon": status_icon_val,

            # Execution metadata
            "execution_id": execution.execution_id,
            "execution_status": execution.execution_status,
            "project_name": execution.project_name,
            # Recipient
            "recipient_name": execution.recipient.name,
            "recipient_email": execution.recipient.email,
            # Execution timing
            "started_at": execution.execution.started_at,
            "completed_at": execution.execution.completed_at,
            "duration": execution.execution.duration,
            "environment": execution.execution.environment,
            "browser": execution.execution.browser,
            # Test summary
            "total_tests": execution.summary.total_tests,
            "passed": execution.summary.passed,
            "failed": execution.summary.failed,
            "skipped": execution.summary.skipped,
            "pass_percentage": execution.summary.pass_percentage,
            # Report links
            "dashboard_url": execution.report.dashboard_url,
            "report_url": execution.report.report_url,
            "logs_url": execution.report.logs_url,
            "screenshots_url": execution.report.screenshots_url,
            # Top failures
            "top_failures": [
                {"test_case": f.test_case, "reason": f.reason}
                for f in execution.top_failures
            ],
            # AI summary (may be None)
            "ai_summary": ai_summary,
            "show_ai_summary": bool(ai_summary),
        }

    def _render_template(
        self,
        template_name: str,
        context: dict[str, Any],
    ) -> str:
        """Render a Jinja2 template with the provided context."""
        try:
            template = self._env.get_template(str(template_name))
            return template.render(context)
        except TemplateNotFound as tn:
            logger.error(
                "Template not found", template_name=template_name
            )
            raise TemplateRenderError(
                template_name,
                f"Template file '{template_name}' was not found: {tn!s}",
            ) from tn
        except Exception as e:
            logger.error(
                "Failed to render template",
                template_name=template_name,
                error=str(e),
            )
            raise TemplateRenderError(
                template_name, f"Jinja2 render error: {e!s}"
            ) from e

    def get_available_templates(self) -> list[str]:
        """List all available email templates in the directory."""
        logger.debug("Listing available templates")
        try:
            return [
                p.name
                for p in TEMPLATES_DIR.glob("*.html")
                if p.is_file()
            ]
        except Exception as e:
            logger.error(
                "Failed to scan templates directory", error=str(e)
            )
            return []
