"""
Clients Package
===============

External API client modules for communicating with external services.

Clients encapsulate all HTTP communication, authentication, error handling,
and response deserialization for external APIs.

Clients:
    - BackendClient: Communicates with the TestMate backend API.
"""

from app.clients.backend_client import BackendClient

__all__ = ["BackendClient"]
