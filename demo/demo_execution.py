import os
from pathlib import Path

from dotenv import load_dotenv

from app.models.execution import (
    ExecutionDetails,
    ExecutionSummary,
    Recipient,
    ReportLinks,
    TestSummary,
    TopFailure,
)


def get_demo_execution() -> ExecutionSummary:
    """Return a realistic ExecutionSummary matching the production schema."""
    # Ensure that we load .env from the root directory
    env_path = Path(__file__).parent.parent / ".env"
    load_dotenv(dotenv_path=env_path)

    recipient_email = os.getenv("DEMO_RECIPIENT_EMAIL")
    if not recipient_email:
        # Fall back to SMTP_FROM or a default if not configured
        recipient_email = os.getenv("SMTP_FROM", "siddharth.rao@example.com")

    return ExecutionSummary(
        execution_id="TM-1001",
        execution_status="COMPLETED",
        project_name="ICICI Banking Portal",
        recipient=Recipient(
            name="Siddharth Rao",
            email=recipient_email,
        ),
        execution=ExecutionDetails(
            started_at="2026-06-21T21:00:00Z",
            completed_at="2026-06-21T21:38:00Z",
            duration="38 minutes",
            environment="Production",
            browser="Chrome",
        ),
        summary=TestSummary(
            total_tests=245,
            passed=240,
            failed=5,
            skipped=0,
            pass_percentage=97.96,
        ),
        report=ReportLinks(
            dashboard_url="https://demo.testmate.ai/dashboard/TM-1001",
            report_url="https://demo.testmate.ai/report/TM-1001",
            logs_url="https://demo.testmate.ai/logs/TM-1001",
            screenshots_url="https://demo.testmate.ai/screenshots/TM-1001",
        ),
        top_failures=[
            TopFailure(
                test_case="Payment Gateway",
                reason="Timeout while validating payment confirmation",
            ),
            TopFailure(
                test_case="Login",
                reason="Session expired unexpectedly",
            ),
            TopFailure(
                test_case="Fund Transfer",
                reason="OTP validation failed",
            ),
        ],
    )
