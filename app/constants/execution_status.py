"""
Execution Status Constants
==========================

Defines the terminal execution states for TestMate execution runs.

IMPORTANT BUSINESS RULE:
    Execution Status is DIFFERENT from Test Results.

    Example: 245 tests executed, 240 passed, 5 failed.
    Execution Status = COMPLETED.

    The execution completed successfully.
    The failed tests indicate defects in the website being tested,
    NOT a failure of the execution engine.

    Execution FAILED should ONLY happen when:
        - Browser Harness crashed
        - Playwright crashed
        - Infrastructure failed
        - Database unavailable
        - Execution aborted / timeout
        - Internal execution failure
"""

from enum import StrEnum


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
