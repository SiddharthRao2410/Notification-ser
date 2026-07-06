"""
FastAPI Application Entry Point
================================

Main application factory and lifecycle management for the
TestMate Notification Service.
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.clients.backend_client import BackendClient
from app.config.settings import get_settings
from app.controllers.notification_controller import router as notification_router
from app.services.email_service import EmailService
from app.utils.logger import logger, setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage application startup and shutdown lifecycle."""
    # ── Startup ──────────────────────────────────────────────────
    setup_logging()
    settings = get_settings()
    logger.info(
        "Starting TestMate Notification Service",
        version=settings.service_version,
        environment=settings.app_env,
        host=settings.app_host,
        port=settings.app_port,
    )

    # Verify SMTP connectivity on startup
    logger.info("Verifying SMTP Gateway connectivity...")
    email_service = EmailService(settings=settings)
    smtp_ok = await email_service.verify_smtp_connection()
    if smtp_ok:
        logger.info("SMTP Gateway connectivity verified successfully.")
    else:
        logger.warning(
            "SMTP Gateway is unreachable or credentials rejected. Notifications may fail."
        )

    # Verify backend API connectivity on startup
    logger.info("Verifying TestMate Backend API connectivity...")
    backend_client = BackendClient(settings=settings)
    backend_ok = await backend_client.health_check()
    if backend_ok:
        logger.info("TestMate Backend API connectivity verified successfully.")
    else:
        logger.warning("TestMate Backend API is unreachable or degraded.")

    # Cache services on app state for access on shutdown
    app.state.backend_client = backend_client

    yield

    # ── Shutdown ─────────────────────────────────────────────────
    logger.info("Shutting down TestMate Notification Service")

    # Close BackendClient HTTP connections
    if hasattr(app.state, "backend_client"):
        await app.state.backend_client.close()
        logger.info("Backend client connections closed.")


def create_app() -> FastAPI:
    """Application factory for the Notification Service.

    Creates and configures the FastAPI instance with all routers,
    middleware, and settings.
    """
    settings = get_settings()

    application = FastAPI(
        title=settings.service_name,
        description=(
            "Notification microservice for the TestMate AI Testing Platform. "
            "Sends professional HTML email notifications when test executions "
            "reach terminal states (Completed, Failed, Partial Success, Cancelled)."
        ),
        version=settings.service_version,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # ── Middleware ────────────────────────────────────────────────
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Routers ──────────────────────────────────────────────────
    application.include_router(
        notification_router,
        prefix="/api/v1",
    )

    # ── Health Checks ─────────────────────────────────────────────
    @application.get(
        "/health",
        tags=["Health"],
        summary="Service health check",
    )
    async def root_health_check() -> dict[str, str]:
        """Return the health status of the service."""
        return {
            "status": "healthy",
            "service": settings.service_name,
            "version": settings.service_version,
            "environment": settings.app_env,
        }

    @application.get(
        "/api/v1/health",
        tags=["Health"],
        summary="Service health check (v1 prefix)",
    )
    async def api_health_check() -> dict[str, str]:
        """Return the health status of the service under v1 path."""
        return {
            "status": "healthy",
            "service": settings.service_name,
            "version": settings.service_version,
            "environment": settings.app_env,
        }

    @application.get(
        "/",
        tags=["Root"],
        summary="Service information",
    )
    async def root() -> dict[str, str]:
        """Return basic service information."""
        return {
            "service": settings.service_name,
            "version": settings.service_version,
            "docs": "/docs",
            "health": "/health",
        }

    return application


# ── Application Instance ─────────────────────────────────────────────
app = create_app()
