"""
Failure Summary Model
=====================

Domain model representing a summarized test case failure.

Each FailureSummary captures the essential details of a single test
case failure, including the test case name, error message, severity,
and optional screenshot reference. These summaries are embedded in
notification emails to give recipients immediate insight into what
went wrong.
"""

from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class FailureSeverity(StrEnum):
    """Severity classification for a test failure.

    Attributes:
        CRITICAL: Test failure that blocks release or core functionality.
        HIGH: Significant failure affecting major features.
        MEDIUM: Moderate failure affecting secondary features.
        LOW: Minor failure with limited impact.
    """

    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class FailureSummary(BaseModel):
    """Domain model for a test case failure summary.

    Attributes:
        id: Unique identifier of the failure summary.
        execution_id: ID of the parent execution.
        test_case_id: ID of the failed test case.
        test_case_name: Human-readable name of the failed test case.
        module_name: Name of the test module or suite.
        error_message: Primary error message from the test runner.
        stack_trace: Full stack trace (if available).
        severity: Severity classification of the failure.
        screenshot_url: URL to a screenshot captured at the point of failure.
        expected_result: What the test expected to happen.
        actual_result: What actually happened.
        step_number: The step in the test case where the failure occurred.
        duration_seconds: Time taken before the test failed.
    """

    id: UUID = Field(
        default_factory=uuid4,
        description="Unique identifier of the failure summary",
    )
    execution_id: UUID = Field(
        ...,
        description="ID of the parent execution",
    )
    test_case_id: UUID | None = Field(
        default=None,
        description="ID of the failed test case",
    )
    test_case_name: str = Field(
        ...,
        description="Human-readable name of the failed test case",
        min_length=1,
        max_length=500,
    )
    module_name: str | None = Field(
        default=None,
        description="Name of the test module or suite",
        max_length=255,
    )
    error_message: str = Field(
        ...,
        description="Primary error message from the test runner",
    )
    stack_trace: str | None = Field(
        default=None,
        description="Full stack trace from the failure",
    )
    severity: FailureSeverity = Field(
        default=FailureSeverity.MEDIUM,
        description="Severity classification",
    )
    screenshot_url: str | None = Field(
        default=None,
        description="URL to screenshot captured at failure point",
    )
    expected_result: str | None = Field(
        default=None,
        description="Expected test outcome",
    )
    actual_result: str | None = Field(
        default=None,
        description="Actual test outcome",
    )
    step_number: int | None = Field(
        default=None,
        description="Step number where the failure occurred",
        ge=1,
    )
    duration_seconds: float | None = Field(
        default=None,
        description="Duration before failure in seconds",
        ge=0,
    )

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": "c3d4e5f6-a7b8-9012-cdef-123456789012",
                "execution_id": "550e8400-e29b-41d4-a716-446655440000",
                "test_case_name": "test_user_login_with_valid_credentials",
                "module_name": "Authentication",
                "error_message": "Expected element '#dashboard' to be visible within 5000ms",
                "severity": "HIGH",
                "step_number": 3,
            }
        },
    }
