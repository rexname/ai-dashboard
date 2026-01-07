"""
Rate limiting middleware for API protection.

Implements a simple in-memory rate limiter that tracks
requests per client IP. For production, use Redis-backed
rate limiting for distributed deployments.
"""

import time
from collections import defaultdict
from dataclasses import dataclass
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class RateLimitInfo:
    """Rate limit tracking information for a client."""

    requests: int
    window_start: float


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    In-memory rate limiting middleware.

    Tracks request counts per client IP within sliding time windows.
    Returns 429 Too Many Requests when limit is exceeded.

    Tradeoffs:
    - Simple in-memory storage: Fast but not suitable for distributed deployments
    - For production with multiple instances, use Redis-backed rate limiting (slowapi)
    - This implementation is suitable for single-instance deployments or development

    Configuration via environment:
    - RATE_LIMIT_PER_MINUTE: Max requests per minute per client
    - RATE_LIMIT_ENABLED: Enable/disable rate limiting
    """

    def __init__(
        self,
        app,
        requests_per_minute: int | None = None,
        exclude_paths: list[str] | None = None,
    ):
        """
        Initialize rate limiter.

        Args:
            app: The ASGI application.
            requests_per_minute: Override default rate limit.
            exclude_paths: Paths to exclude from rate limiting.
        """
        super().__init__(app)
        self.requests_per_minute = requests_per_minute or settings.RATE_LIMIT_PER_MINUTE
        self.window_seconds = 60
        self.enabled = settings.RATE_LIMIT_ENABLED

        # In-memory storage: IP -> RateLimitInfo
        self._clients: dict[str, RateLimitInfo] = defaultdict(
            lambda: RateLimitInfo(requests=0, window_start=time.time())
        )

        # Paths to exclude from rate limiting
        self.exclude_paths = set(
            exclude_paths
            or [
                "/health",
                "/docs",
                "/redoc",
                "/openapi.json",
            ]
        )

        # Cleanup interval
        self._last_cleanup = time.time()
        self._cleanup_interval = 300  # 5 minutes

    async def dispatch(
        self,
        request: Request,
        call_next: Callable,
    ) -> Response:
        """
        Process request with rate limiting.

        Args:
            request: The incoming request.
            call_next: The next middleware/route handler.

        Returns:
            Response, or 429 if rate limited.
        """
        # Skip if disabled
        if not self.enabled:
            return await call_next(request)

        # Skip excluded paths
        if request.url.path in self.exclude_paths:
            return await call_next(request)

        # Get client identifier
        client_id = self._get_client_id(request)

        # Check rate limit
        is_allowed, retry_after = self._check_rate_limit(client_id)

        if not is_allowed:
            logger.warning(
                "Rate limit exceeded",
                client_id=client_id,
                path=request.url.path,
                retry_after=retry_after,
            )
            return self._rate_limit_response(retry_after)

        # Process request
        response = await call_next(request)

        # Add rate limit headers
        remaining = self._get_remaining_requests(client_id)
        response.headers["X-RateLimit-Limit"] = str(self.requests_per_minute)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(self._get_reset_time(client_id))

        return response

    def _get_client_id(self, request: Request) -> str:
        """
        Get unique client identifier.

        Uses IP address, with support for X-Forwarded-For header.

        Args:
            request: The incoming request.

        Returns:
            Client identifier string.
        """
        # Check forwarded header first
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()

        # Check real IP header
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip

        # Fall back to direct client
        if request.client:
            return request.client.host

        return "unknown"

    def _check_rate_limit(self, client_id: str) -> tuple[bool, int]:
        """
        Check if client is within rate limit.

        Args:
            client_id: The client identifier.

        Returns:
            Tuple of (is_allowed, retry_after_seconds).
        """
        current_time = time.time()

        # Periodic cleanup of old entries
        if current_time - self._last_cleanup > self._cleanup_interval:
            self._cleanup_old_entries(current_time)

        # Get or create client info
        client_info = self._clients[client_id]

        # Check if window has expired
        window_elapsed = current_time - client_info.window_start
        if window_elapsed >= self.window_seconds:
            # Reset window
            client_info.requests = 1
            client_info.window_start = current_time
            return True, 0

        # Check if within limit
        if client_info.requests < self.requests_per_minute:
            client_info.requests += 1
            return True, 0

        # Rate limited
        retry_after = int(self.window_seconds - window_elapsed) + 1
        return False, retry_after

    def _get_remaining_requests(self, client_id: str) -> int:
        """Get remaining requests for client in current window."""
        if client_id not in self._clients:
            return self.requests_per_minute

        client_info = self._clients[client_id]
        remaining = self.requests_per_minute - client_info.requests
        return max(0, remaining)

    def _get_reset_time(self, client_id: str) -> int:
        """Get timestamp when rate limit window resets."""
        if client_id not in self._clients:
            return int(time.time()) + self.window_seconds

        client_info = self._clients[client_id]
        return int(client_info.window_start + self.window_seconds)

    def _rate_limit_response(self, retry_after: int) -> JSONResponse:
        """
        Generate rate limit exceeded response.

        Args:
            retry_after: Seconds until rate limit resets.

        Returns:
            JSONResponse with 429 status.
        """
        return JSONResponse(
            status_code=429,
            content={
                "error": {
                    "code": "RATE_LIMIT_EXCEEDED",
                    "message": "Rate limit exceeded. Please try again later.",
                    "details": {
                        "retry_after": retry_after,
                        "limit": self.requests_per_minute,
                    },
                }
            },
            headers={
                "Retry-After": str(retry_after),
                "X-RateLimit-Limit": str(self.requests_per_minute),
                "X-RateLimit-Remaining": "0",
            },
        )

    def _cleanup_old_entries(self, current_time: float) -> None:
        """
        Remove expired rate limit entries.

        Args:
            current_time: Current timestamp.
        """
        expired_clients = [
            client_id
            for client_id, info in self._clients.items()
            if current_time - info.window_start > self.window_seconds * 2
        ]

        for client_id in expired_clients:
            del self._clients[client_id]

        self._last_cleanup = current_time

        if expired_clients:
            logger.debug(
                "Cleaned up rate limit entries",
                count=len(expired_clients),
            )
