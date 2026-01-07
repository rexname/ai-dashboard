"""
Request ID middleware for request tracing.

Generates a unique request ID for each incoming request and
attaches it to the response headers and logging context.
"""

import uuid
from contextvars import ContextVar
from typing import Callable

import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

# Context variable to store request ID across async contexts
request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)


def get_request_id() -> str | None:
    """Get the current request ID from context."""
    return request_id_var.get()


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
        token = request_id_var.set(request_id)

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
            request_id_var.reset(token)
            structlog.contextvars.clear_contextvars()


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware for logging request/response information.

    Logs:
    - Request start with method, path, and client info
    - Response completion with status code and duration
    """

    def __init__(self, app, exclude_paths: list[str] | None = None):
        """
        Initialize logging middleware.

        Args:
            app: The ASGI application.
            exclude_paths: List of paths to exclude from logging (e.g., health checks).
        """
        super().__init__(app)
        self.exclude_paths = set(exclude_paths or ["/health", "/metrics", "/docs", "/openapi.json"])
        self.logger = structlog.get_logger("request")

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

        import time

        start_time = time.perf_counter()

        # Log request start
        self.logger.info(
            "Request started",
            client_ip=self._get_client_ip(request),
            user_agent=request.headers.get("user-agent", "unknown"),
        )

        try:
            response = await call_next(request)

            # Calculate duration
            duration_ms = (time.perf_counter() - start_time) * 1000

            # Log request completion
            self.logger.info(
                "Request completed",
                status_code=response.status_code,
                duration_ms=round(duration_ms, 2),
            )

            return response

        except Exception as e:
            # Calculate duration
            duration_ms = (time.perf_counter() - start_time) * 1000

            # Log error
            self.logger.error(
                "Request failed",
                error=str(e),
                error_type=type(e).__name__,
                duration_ms=round(duration_ms, 2),
            )
            raise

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
            # Take the first IP in the chain
            return forwarded_for.split(",")[0].strip()

        # Check for real IP header
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip

        # Fall back to direct client
        if request.client:
            return request.client.host

        return "unknown"
