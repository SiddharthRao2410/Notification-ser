"""
Execution Model
===============

Domain model representing a test execution run in the TestMate platform.

An Execution encapsulates all information about a single test run,
including the project context, test case statistics, timing, status,
and associated user. This data is fetched from the TestMate backend
and used to generate notification emails.

Lifecycle:
    1. TestMate backend creates an Execution when a test run starts.
    2. Playwright harness executes test cases against the target application.
    3. Execution reaches a terminal status (COMPLETED, FAILED, CANCELLED).
    4. Backend calls the Notification Service with the execution ID.
    5. Notification Service fetches the full Execution via the backend API.
"""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field


class ExecutionStatus(StrEnum):
    """Terminal states for a test execution.

    Attributes:
        COMPLETED: Execution engine ran all tests to completion.
        FAILED: Execution engine encountered an infrastructure failure.
        CANCELLED: Execution was manually cancelled by a user.
    """

    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class Execution(BaseModel):
    """Domain model for a TestMate test execution.

    Attributes:
        id: Unique identifier of the execution.
        project_id: ID of the project this execution belongs to.
        project_name: Human-readable name of the project.
        brd_id: ID of the BRD that generated the test cases.
        brd_name: Human-readable name of the BRD document.
        status: Terminal status of the execution.
        total_test_cases: Total number of test cases in the run.
        passed: Number of test cases that passed.
        failed: Number of test cases that failed.
        skipped: Number of test cases that were skipped.
        duration_seconds: Total execution duration in seconds.
        started_at: Timestamp when execution began.
        completed_at: Timestamp when execution reached terminal state.
        triggered_by: User who initiated the execution.
        environment: Target environment (e.g., staging, production).
        browser: Browser used for execution (e.g., chromium, firefox).
        dashboard_url: Direct link to the execution in the TestMate dashboard.
        failure_summaries: List of failure summary IDs (if any).
        created_at: Record creation timestamp.
        updated_at: Record last-updated timestamp.
    """

    id: UUID = Field(
        ...,
        description="Unique identifier of the execution",
    )
    project_id: UUID = Field(
        ...,
        description="ID of the parent project",
    )
    project_name: str = Field(
        ...,
        description="Human-readable project name",
        min_length=1,
        max_length=255,
    )
    brd_id: UUID | None = Field(
        default=None,
        description="ID of the BRD that generated the test cases",
    )
    brd_name: str | None = Field(
        default=None,
        description="Human-readable name of the BRD document",
        max_length=500,
    )
    status: ExecutionStatus = Field(
        ...,
        description="Terminal status of the execution",
    )
    total_test_cases: int = Field(
        default=0,
        description="Total number of test cases in the run",
        ge=0,
    )
    passed: int = Field(
        default=0,
        description="Number of passing test cases",
        ge=0,
    )
    failed: int = Field(
        default=0,
        description="Number of failing test cases",
        ge=0,
    )
    skipped: int = Field(
        default=0,
        description="Number of skipped test cases",
        ge=0,
    )
    duration_seconds: float | None = Field(
        default=None,
        description="Total execution duration in seconds",
        ge=0,
    )
    started_at: datetime | None = Field(
        default=None,
        description="Timestamp when execution started",
    )
    completed_at: datetime | None = Field(
        default=None,
        description="Timestamp when execution completed",
    )
    triggered_by: str | None = Field(
        default=None,
        description="Email or username of the user who triggered the execution",
    )
    environment: str | None = Field(
        default=None,
        description="Target environment name (e.g., staging, production)",
    )
    browser: str | None = Field(
        default=None,
        description="Browser used for execution (e.g., chromium, firefox, webkit)",
    )
    dashboard_url: str | None = Field(
        default=None,
        description="Direct link to this execution in the TestMate dashboard",
    )
    failure_summary_ids: list[UUID] = Field(
        default_factory=list,
        description="List of associated failure summary IDs",
    )
    notification_recipients: list[str] = Field(
        default_factory=list,
        description="Email addresses to notify about this execution",
    )
    created_at: datetime | None = Field(
        default=None,
        description="Record creation timestamp",
    )
    updated_at: datetime | None = Field(
        default=None,
        description="Record last-updated timestamp",
    )

    model_config = {
        "from_attributes": True,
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
            }
        },
    }


# ── Backend Contract Models ──────────────────────────────────────────
# These models map EXACTLY to the JSON returned by:
#   GET /api/v1/notifications/executions/{executionId}


class Recipient(BaseModel):
    """Recipient details from the backend response."""

    name: str
    email: str


class ExecutionDetails(BaseModel):
    """Execution timing details from the backend response."""

    started_at: str = Field(alias="startedAt")
    completed_at: str = Field(alias="completedAt")
    duration: str
    environment: str
    browser: str

    model_config = {"populate_by_name": True}


class TestSummary(BaseModel):
    """Test result summary from the backend response."""

    __test__ = False

    total_tests: int = Field(alias="totalTests")
    passed: int
    failed: int
    skipped: int
    pass_percentage: float = Field(alias="passPercentage")

    model_config = {"populate_by_name": True}


class ReportLinks(BaseModel):
    """Report download URLs from the backend response."""

    dashboard_url: str = Field(alias="dashboardUrl")
    report_url: str | None = Field(default=None, alias="reportUrl")
    logs_url: str | None = Field(default=None, alias="logsUrl")
    screenshots_url: str | None = Field(
        default=None, alias="screenshotsUrl"
    )

    model_config = {"populate_by_name": True}


class TopFailure(BaseModel):
    """A single top failure entry from the backend response."""

    test_case: str = Field(alias="testCase")
    reason: str

    model_config = {"populate_by_name": True}


class ExecutionSummary(BaseModel):
    """Domain model summarizing a test execution run for notifications.

    Maps EXACTLY to the JSON contract returned by the backend:
        GET /api/v1/notifications/executions/{executionId}

    Example backend response::

        {
          "executionId": "TM-1001",
          "executionStatus": "COMPLETED",
          "projectName": "Insurance Portal",
          "recipient": { "name": "John", "email": "john@test.com" },
          "execution": { ... },
          "summary": { ... },
          "report": { ... },
          "topFailures": [ ... ]
        }
    """

    execution_id: str = Field(alias="executionId")
    execution_status: str = Field(alias="executionStatus")
    project_name: str = Field(alias="projectName")
    recipient: Recipient
    execution: ExecutionDetails
    summary: TestSummary
    report: ReportLinks
    top_failures: list[TopFailure] = Field(
        default_factory=list, alias="topFailures"
    )

    model_config = {
        "populate_by_name": True,
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "executionId": "TM-1001",
                "executionStatus": "COMPLETED",
                "projectName": "Insurance Portal",
                "recipient": {
                    "name": "John",
                    "email": "john@test.com",
                },
                "execution": {
                    "startedAt": "2026-06-15T22:00:00Z",
                    "completedAt": "2026-06-15T22:05:30Z",
                    "duration": "5m 30s",
                    "environment": "QA",
                    "browser": "Chrome",
                },
                "summary": {
                    "totalTests": 245,
                    "passed": 240,
                    "failed": 5,
                    "skipped": 0,
                    "passPercentage": 97.95,
                },
                "report": {
                    "dashboardUrl": "https://app.testmate.ai/executions/TM-1001",
                    "reportUrl": "https://app.testmate.ai/reports/TM-1001",
                    "logsUrl": "https://app.testmate.ai/logs/TM-1001",
                    "screenshotsUrl": "https://app.testmate.ai/screenshots/TM-1001",
                },
                "topFailures": [
                    {
                        "testCase": "Payment Flow",
                        "reason": "Timeout waiting for element",
                    }
                ],
            }
        },
    }
