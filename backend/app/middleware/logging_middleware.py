"""
Logging middleware for request/response tracking.

Provides structured logging for all HTTP requests with:
- Request ID generation and tracking
- Request/response timing
- Client information logging
- Error tracking
"""

import time
import uuid
from contextvars import ContextVar
from typing import Callable

import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

# Context variable to store request ID across async contexts
request_id_ctx: ContextVar[str | None] = ContextVar("request_id", default=None)


def get_request_id() -> str | None:
    """Get the current request ID from context."""
    return request_id_ctx.get()


def set_request_id(request_id: str) -> None:
    """Set the request ID in context."""
    request_id_ctx.set(request_id)


class RequestIDMiddleware(BaseHTTPMiddleware):
    """
    Middleware that generates and tracks request IDs.

    For each incoming request:
    1. Extracts existing request ID from X-Request-ID header or generates new one
    2. Stores request ID in context variable for logging
    3. Adds request ID to response headers

    This enables request tracing across logs and distributed systems.
    """

    HEADER_NAME = "X-Request-ID"

    async def dispatch(
        self,
        request: Request,
        call_next: Callable,
    ) -> Response:
        """
        Process request with request ID tracking.

        Args:
            request: The incoming request.
            call_next: The next middleware/route handler.

        Returns:
            Response with X-Request-ID header.
        """
        # Get or generate request ID
        request_id = request.headers.get(self.HEADER_NAME)
        if not request_id:
            request_id = str(uuid.uuid4())

        # Store in context variable
        token = request_id_ctx.set(request_id)

        # Bind request ID to structlog context
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            path=request.url.path,
            method=request.method,
        )

        try:
            # Process request
            response = await call_next(request)

            # Add request ID to response headers
            response.headers[self.HEADER_NAME] = request_id

            return response

        finally:
            # Reset context variable
            request_id_ctx.reset(token)


class LoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware for logging request/response information.

    Logs:
    - Request start with method, path, and client info
    - Response completion with status code and duration
    - Errors with full context

    Excludes certain paths (health checks, docs) from verbose logging.
    """

    # Paths to exclude from request logging
    EXCLUDE_PATHS = frozenset(
        [
            "/health",
            "/healthz",
            "/ready",
            "/readiness",
            "/metrics",
            "/docs",
            "/redoc",
            "/openapi.json",
            "/favicon.ico",
        ]
    )

    def __init__(self, app, exclude_paths: list[str] | None = None):
        """
        Initialize logging middleware.

        Args:
            app: The ASGI application.
            exclude_paths: Additional paths to exclude from logging.
        """
        super().__init__(app)
        if exclude_paths:
            self.exclude_paths = self.EXCLUDE_PATHS | set(exclude_paths)
        else:
            self.exclude_paths = self.EXCLUDE_PATHS
        self.logger = structlog.get_logger("http")

    async def dispatch(
        self,
        request: Request,
        call_next: Callable,
    ) -> Response:
        """
        Process request with logging.

        Args:
            request: The incoming request.
            call_next: The next middleware/route handler.

        Returns:
            Response from the application.
        """
        # Skip logging for excluded paths
        if request.url.path in self.exclude_paths:
            return await call_next(request)

        # Get request info
        client_ip = self._get_client_ip(request)
        user_agent = request.headers.get("user-agent", "unknown")
        content_length = request.headers.get("content-length", "0")

        # Start timing
        start_time = time.perf_counter()

        # Log request start
        self.logger.info(
            "Request started",
            client_ip=client_ip,
            user_agent=user_agent[:100] if user_agent else None,  # Truncate long user agents
            content_length=content_length,
            query_string=str(request.query_params) if request.query_params else None,
        )

        # Process request and track status
        status_code = 500
        error_message = None

        try:
            response = await call_next(request)
            status_code = response.status_code
            return response

        except Exception as e:
            error_message = str(e)
            raise

        finally:
            # Calculate duration
            duration_ms = (time.perf_counter() - start_time) * 1000

            # Log based on outcome
            log_data = {
                "status_code": status_code,
                "duration_ms": round(duration_ms, 2),
            }

            if error_message:
                self.logger.error(
                    "Request failed",
                    error=error_message,
                    **log_data,
                )
            elif status_code >= 500:
                self.logger.error(
                    "Request completed with server error",
                    **log_data,
                )
            elif status_code >= 400:
                self.logger.warning(
                    "Request completed with client error",
                    **log_data,
                )
            else:
                self.logger.info(
                    "Request completed",
                    **log_data,
                )

    def _get_client_ip(self, request: Request) -> str:
        """
        Extract client IP from request.

        Handles X-Forwarded-For header for proxied requests.

        Args:
            request: The incoming request.

        Returns:
            Client IP address string.
        """
        # Check for forwarded header (behind proxy/load balancer)
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            # Take the first IP in the chain (original client)
            return forwarded_for.split(",")[0].strip()

        # Check for real IP header (nginx)
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip

        # Fall back to direct client
        if request.client:
            return request.client.host

        return "unknown"


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware to add security headers to responses.

    Adds headers for:
    - Content Security Policy
    - X-Content-Type-Options
    - X-Frame-Options
    - Referrer-Policy
    """

    async def dispatch(
        self,
        request: Request,
        call_next: Callable,
    ) -> Response:
        """Add security headers to response."""
        response = await call_next(request)

        # Security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["X-XSS-Protection"] = "1; mode=block"

        # Only add CSP for HTML responses
        content_type = response.headers.get("content-type", "")
        if "text/html" in content_type:
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline'; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: https:; "
                "font-src 'self' data:; "
                "connect-src 'self'"
            )

        return response
