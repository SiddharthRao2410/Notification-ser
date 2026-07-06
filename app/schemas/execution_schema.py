"""
Execution Schemas
=================

Pydantic schemas for deserializing execution data from the TestMate
backend API response.

These schemas map to the JSON structure returned by:
    GET /api/v1/notifications/executions/{executionId}
"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class FailureSummaryResponse(BaseModel):
    """Schema for a failure summary in the backend API response.

    Attributes:
        id: Unique identifier of the failure summary.
        test_case_id: ID of the failed test case.
        test_case_name: Name of the failed test case.
        module_name: Test module or suite name.
        error_message: Primary error message.
        stack_trace: Full stack trace (if available).
        severity: Failure severity (CRITICAL, HIGH, MEDIUM, LOW).
        screenshot_url: URL to failure screenshot.
        expected_result: Expected outcome.
        actual_result: Actual outcome.
        step_number: Step where the failure occurred.
        duration_seconds: Duration before failure.
    """

    id: UUID
    test_case_id: UUID | None = None
    test_case_name: str
    module_name: str | None = None
    error_message: str
    stack_trace: str | None = None
    severity: str = "MEDIUM"
    screenshot_url: str | None = None
    expected_result: str | None = None
    actual_result: str | None = None
    step_number: int | None = None
    duration_seconds: float | None = None


class UserResponse(BaseModel):
    """Schema for a user in the backend API response.

    Attributes:
        id: Unique user identifier.
        email: User's email address.
        full_name: Display name.
        first_name: First name.
        last_name: Last name.
        role: Platform role.
        notification_enabled: Whether notifications are active for this user.
        timezone: Preferred timezone (IANA format).
    """

    id: UUID
    email: str
    full_name: str
    first_name: str | None = None
    last_name: str | None = None
    role: str | None = None
    notification_enabled: bool = True
    timezone: str = "UTC"


class ExecutionResponse(BaseModel):
    """Schema for the full execution payload from the backend API.

    This is the primary data structure returned by:
        GET /api/v1/notifications/executions/{executionId}

    It includes execution metadata, test statistics, failure details,
    and the list of users to notify.

    Attributes:
        id: Execution unique identifier.
        project_id: Parent project ID.
        project_name: Project display name.
        brd_id: BRD document ID.
        brd_name: BRD document name.
        status: Execution terminal status.
        total_test_cases: Total test cases in the run.
        passed: Number of passed test cases.
        failed: Number of failed test cases.
        skipped: Number of skipped test cases.
        duration_seconds: Total execution duration.
        started_at: Execution start timestamp.
        completed_at: Execution completion timestamp.
        triggered_by: User who triggered the execution.
        environment: Target environment name.
        browser: Browser used.
        dashboard_url: Link to execution in dashboard.
        failure_summaries: List of failure detail objects.
        notification_recipients: List of user objects to notify.
    """

    id: UUID
    project_id: UUID
    project_name: str
    brd_id: UUID | None = None
    brd_name: str | None = None
    status: str
    total_test_cases: int = 0
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    duration_seconds: float | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    triggered_by: str | None = None
    environment: str | None = None
    browser: str | None = None
    dashboard_url: str | None = None
    failure_summaries: list[FailureSummaryResponse] = Field(default_factory=list)
    notification_recipients: list[UserResponse] = Field(default_factory=list)

    model_config = {
        "json_schema_extra": {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "project_id": "660e8400-e29b-41d4-a716-446655440001",
                "project_name": "TestMate Web App",
                "status": "COMPLETED",
                "total_test_cases": 42,
                "passed": 40,
                "failed": 2,
                "skipped": 0,
                "duration_seconds": 325.7,
                "triggered_by": "john@testmate.ai",
                "environment": "staging",
                "browser": "chromium",
                "failure_summaries": [],
                "notification_recipients": [],
            }
        }
    }
