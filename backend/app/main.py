"""
AI Trading Journal Dashboard - Main FastAPI Application.

This module configures and creates the FastAPI application with:
- CORS middleware for frontend communication
- Custom middleware for logging, request tracking, and rate limiting
- API routes organized by domain
- Database lifecycle management
- Health check endpoints
"""

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import api_router
from app.core.config import settings
from app.core.database import dispose_engine, init_db
from app.core.exceptions import AppException
from app.core.logging import get_logger, setup_logging
from app.middleware.logging_middleware import LoggingMiddleware, RequestIDMiddleware
from app.middleware.rate_limit import RateLimitMiddleware

# Setup structured logging
setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.

    Handles startup and shutdown events:
    - Startup: Initialize database, log configuration
    - Shutdown: Close database connections, cleanup resources
    """
    # Startup
    logger.info(
        "Starting application",
        app_name=settings.APP_NAME,
        environment=settings.APP_ENV,
        debug=settings.DEBUG,
    )

    # Database initialization is handled by Alembic migrations
    # Do NOT call init_db() here as it conflicts with Alembic
    # Run: alembic upgrade head
    logger.info("Database migrations should be run via Alembic")

    logger.info("Application started successfully")

    yield

    # Shutdown
    logger.info("Shutting down application")
    await dispose_engine()
    logger.info("Application shutdown complete")


def create_application() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        Configured FastAPI application instance.
    """
    app = FastAPI(
        title=settings.APP_NAME,
        description=(
            "AI Trading Journal Dashboard API - "
            "A comprehensive trading journal with AI-powered insights and analytics."
        ),
        version="1.0.0",
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
        openapi_url="/openapi.json" if settings.DEBUG else None,
        lifespan=lifespan,
    )

    # Add custom middleware (order matters - last added is first executed)
    # So we add CORS LAST to ensure it runs FIRST and handles OPTIONS preflight
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(LoggingMiddleware)
    app.add_middleware(RateLimitMiddleware)

    # Configure CORS - added LAST so it runs FIRST
    # This ensures preflight OPTIONS requests are handled before other middleware
    # In development, allow all origins for easier testing
    cors_origins = (
        ["*"]
        if settings.is_development
        else [str(origin) for origin in settings.BACKEND_CORS_ORIGINS] or ["*"]
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True
        if not settings.is_development
        else False,  # Can't use credentials with wildcard
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-RateLimit-Limit", "X-RateLimit-Remaining"],
    )

    # Register exception handlers
    register_exception_handlers(app)

    # Include API routes
    app.include_router(api_router, prefix=settings.API_V1_PREFIX)

    # Health check endpoints (outside of API prefix)
    register_health_endpoints(app)

    return app


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers."""

    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
        """Handle application-specific exceptions."""
        logger.warning(
            "Application exception",
            error_code=exc.code,
            error_message=exc.message,
            path=request.url.path,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=exc.to_dict(),
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        """Handle unexpected exceptions."""
        logger.error(
            "Unhandled exception",
            error=str(exc),
            error_type=type(exc).__name__,
            path=request.url.path,
            exc_info=True,
        )

        # Return generic error in production, detailed in development
        if settings.is_production:
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "error": {
                        "code": "INTERNAL_ERROR",
                        "message": "An unexpected error occurred",
                    }
                },
            )
        else:
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "error": {
                        "code": "INTERNAL_ERROR",
                        "message": str(exc),
                        "type": type(exc).__name__,
                    }
                },
            )


def register_health_endpoints(app: FastAPI) -> None:
    """Register health check endpoints."""

    @app.get("/health", tags=["Health"])
    async def health_check() -> dict[str, Any]:
        """
        Basic health check endpoint.

        Returns simple status for load balancer health checks.
        """
        return {
            "status": "healthy",
            "app": settings.APP_NAME,
            "version": "1.0.0",
        }

    @app.get("/health/ready", tags=["Health"])
    async def readiness_check() -> dict[str, Any]:
        """
        Readiness check endpoint.

        Checks if the application is ready to serve traffic.
        Can be extended to check database connectivity, etc.
        """
        # TODO: Add database connectivity check
        return {
            "status": "ready",
            "checks": {
                "database": "ok",  # Would actually check connection
                "ai_service": "ok" if settings.AI_SERVICE_ENABLED else "disabled",
            },
        }

    @app.get("/health/live", tags=["Health"])
    async def liveness_check() -> dict[str, str]:
        """
        Liveness check endpoint.

        Simple check that the application process is running.
        """
        return {"status": "alive"}


# Create the application instance
app = create_application()


# Development server entry point
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.is_development,
        log_level=settings.LOG_LEVEL.lower(),
    )
