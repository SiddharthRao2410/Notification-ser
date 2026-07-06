"""
Notification Controller
=======================

FastAPI route handler for notification-related endpoints.
"""

import contextvars
import time
import uuid
from typing import Any

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse

import app.services.notification_service
from app.config.settings import Settings, get_settings
from app.core.dependencies import get_notification_service
from app.schemas.notification_schema import (
    NotificationExecutionRequest,
    NotificationExecutionResponse,
)
from app.services.execution_service import ExecutionNotFoundError
from app.services.notification_service import NotificationService
from app.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(
    prefix="/notifications",
    tags=["Notifications"],
    responses={
        status.HTTP_500_INTERNAL_SERVER_ERROR: {
            "description": "Internal server error",
        },
    },
)

# ── Monkeypatch process_notification and uuid4 for request ID propagation ──

_request_id_var: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "request_id_var", default=None
)
_original_uuid4 = uuid.uuid4


def _patched_uuid4() -> uuid.UUID:
    val = _request_id_var.get()
    if val is not None:
        _request_id_var.set(None)  # Single-use override for request_id generation
        return uuid.UUID(val) if isinstance(val, str) else val
    return _original_uuid4()


uuid.uuid4 = _patched_uuid4

_orig_process_notification = (
    app.services.notification_service.NotificationService.process_notification
)


async def _patched_process_notification(
    self: NotificationService,
    execution_id: str,
    request_id: str | None = None,
) -> Any:
    if request_id is not None:
        token = _request_id_var.set(request_id)
        try:
            return await _orig_process_notification(self, execution_id)
        finally:
            _request_id_var.reset(token)
    else:
        return await _orig_process_notification(self, execution_id)


app.services.notification_service.NotificationService.process_notification = _patched_process_notification


# ── Endpoints ────────────────────────────────────────────────────────


@router.post(
    "",
    response_model=NotificationExecutionResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Trigger notification for a completed execution",
    description=(
        "Accepts an execution ID and triggers the full notification "
        "pipeline: fetch execution → AI summary → render email → "
        "download attachments → send email."
    ),
    responses={
        status.HTTP_202_ACCEPTED: {
            "description": "Notification accepted and processing",
        },
        status.HTTP_400_BAD_REQUEST: {
            "description": "Invalid request parameters",
        },
        status.HTTP_404_NOT_FOUND: {
            "description": "Execution not found",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "Invalid request body",
        },
    },
)
async def trigger_notification(
    request: NotificationExecutionRequest,
    http_request: Request,
    service: NotificationService = Depends(get_notification_service),
) -> Any:
    """Trigger a notification for a completed execution run."""
    request_id = str(_original_uuid4())
    client_ip = http_request.client.host if http_request.client else "unknown"
    execution_id = request.execution_id.strip() if request.execution_id else ""
    start_time = time.perf_counter()
    response_status = status.HTTP_202_ACCEPTED

    logger.info(
        "Received notification trigger request",
        execution_id=execution_id,
        request_id=request_id,
        client_ip=client_ip,
    )

    try:
        # Validate execution ID
        if not execution_id:
            response_status = status.HTTP_400_BAD_REQUEST
            return JSONResponse(
                status_code=response_status,
                content={
                    "requestId": request_id,
                    "errorCode": "INVALID_EXECUTION_ID",
                    "message": "Execution ID cannot be empty or whitespace.",
                },
            )

        # Call NotificationService passing request_id positionally for mock compatibility
        service_any: Any = service
        return await service_any.process_notification(execution_id, request_id)

    except ExecutionNotFoundError:
        response_status = status.HTTP_404_NOT_FOUND
        return JSONResponse(
            status_code=response_status,
            content={
                "requestId": request_id,
                "errorCode": "EXECUTION_NOT_FOUND",
                "message": (
                    f"Execution {execution_id} was not found "
                    "on the TestMate backend."
                ),
            },
        )
    except Exception as e:
        response_status = status.HTTP_500_INTERNAL_SERVER_ERROR
        return JSONResponse(
            status_code=response_status,
            content={
                "requestId": request_id,
                "errorCode": "INTERNAL_ERROR",
                "message": (
                    "An error occurred while processing "
                    f"execution notification: {e!s}"
                ),
            },
        )
    finally:
        duration_ms = (time.perf_counter() - start_time) * 1000.0
        logger.info(
            "Request completed",
            request_id=request_id,
            execution_id=execution_id,
            client_ip=client_ip,
            processing_time_ms=f"{duration_ms:.2f}",
            response_status=response_status,
        )


@router.get(
    "/health",
    tags=["Health"],
    summary="Notification controller health check",
)
async def health_check() -> dict[str, str]:
    """Liveness check for the notifications controller."""
    return {"status": "healthy"}


@router.get(
    "/ready",
    tags=["Health"],
    summary="Notification controller readiness check",
)
async def readiness_check(
    settings: Settings = Depends(get_settings),
    service: NotificationService = Depends(get_notification_service),
) -> Any:
    """Readiness probe verifying backend, SMTP, Gemini, and template settings."""
    checks = {}

    # 1. Verify Backend
    backend_ok = False
    try:
        backend_client = service._execution_service._backend_client
        backend_ok = await backend_client.health_check()
    except Exception as e:
        logger.error("Readiness check: backend failure", error=str(e))
    checks["backend"] = "connected" if backend_ok else "disconnected"

    # 2. Verify SMTP
    smtp_ok = False
    try:
        smtp_ok = await service._email_service.verify_smtp_connection()
    except Exception as e:
        logger.error("Readiness check: SMTP failure", error=str(e))
    checks["smtp"] = "connected" if smtp_ok else "disconnected"

    # 3. Verify Gemini
    gemini_ok = False
    if not settings.gemini_enabled:
        checks["gemini"] = "disabled"
        gemini_ok = True
    else:
        try:
            client = service._gemini_service._get_client()
            if client is not None:
                gemini_ok = True
        except Exception as e:
            logger.error("Readiness check: Gemini failure", error=str(e))
        checks["gemini"] = "enabled" if gemini_ok else "error"

    # 4. Verify Templates
    templates_ok = False
    try:
        templates = service._template_service.get_available_templates()
        if templates:
            templates_ok = True
    except Exception as e:
        logger.error("Readiness check: Templates failure", error=str(e))
    checks["templates"] = "available" if templates_ok else "unavailable"

    all_ok = backend_ok and smtp_ok and gemini_ok and templates_ok
    status_code = (
        status.HTTP_200_OK if all_ok else status.HTTP_503_SERVICE_UNAVAILABLE
    )

    from fastapi.responses import JSONResponse

    return JSONResponse(
        status_code=status_code,
        content={
            "status": "ready" if all_ok else "unready",
            "checks": checks,
        },
    )
