"""
Tests Package
=============

Test suite for the TestMate Notification Service.

Structure:
    tests/
    ├── __init__.py          # This file
    ├── conftest.py          # Shared fixtures and test configuration
    ├── unit/                # Unit tests for individual components
    │   ├── test_notification_service.py
    │   ├── test_execution_service.py
    │   ├── test_email_service.py
    │   └── test_template_service.py
    ├── integration/         # Integration tests for API endpoints
    │   └── test_notification_controller.py
    └── fixtures/            # Shared test data fixtures
        └── __init__.py

Running Tests:
    $ pytest                           # Run all tests
    $ pytest tests/unit/               # Run unit tests only
    $ pytest tests/integration/        # Run integration tests only
    $ pytest -v --cov=app              # Run with verbose output and coverage
    $ pytest -k "test_notification"    # Run tests matching pattern
"""
