"""
FastAPI dependency injection utilities.

Provides reusable dependencies for:
- Database session management
- Authentication and authorization
- Rate limiting
- Pagination
"""

from typing import Annotated

from fastapi import Depends, Header, HTTPException, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.core.exceptions import (
    AuthenticationError,
    InvalidTokenError,
    NotFoundError,
)
from app.core.logging import get_logger
from app.core.security import verify_token
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.services.ai_service import AIService
from app.services.analytics_service import AnalyticsService
from app.services.auth_service import AuthService
from app.services.trade_service import TradeService

logger = get_logger(__name__)

# Security scheme for JWT authentication
security = HTTPBearer(auto_error=False)


# Type alias for database session dependency
AsyncSessionDep = Annotated[AsyncSession, Depends(get_async_session)]


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
    session: AsyncSessionDep,
) -> User:
    """
    Dependency to get the current authenticated user.

    Validates the JWT access token and retrieves the user from the database.

    Args:
        credentials: HTTP Bearer credentials from Authorization header.
        session: Async database session.

    Returns:
        The authenticated User instance.

    Raises:
        HTTPException: 401 if token is missing or invalid.
        HTTPException: 401 if user not found or inactive.
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials

    # Verify token
    payload = verify_token(token, token_type="access")
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Get user from database
    user_id = int(payload.get("sub", 0))
    user_repo = UserRepository(session)
    user = await user_repo.get(user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is deactivated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """
    Dependency to get the current active user.

    Ensures the user is active. Use this for endpoints that require
    an active user account.

    Args:
        current_user: User from get_current_user dependency.

    Returns:
        The active User instance.

    Raises:
        HTTPException: 403 if user is not active.
    """
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user account",
        )
    return current_user


async def get_current_verified_user(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> User:
    """
    Dependency to get a verified user.

    Ensures the user has verified their email. Use this for
    sensitive operations that require email verification.

    Args:
        current_user: Active user from get_current_active_user dependency.

    Returns:
        The verified User instance.

    Raises:
        HTTPException: 403 if user is not verified.
    """
    if not current_user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email verification required",
        )
    return current_user


# Type aliases for current user dependencies
CurrentUser = Annotated[User, Depends(get_current_user)]
ActiveUser = Annotated[User, Depends(get_current_active_user)]
VerifiedUser = Annotated[User, Depends(get_current_verified_user)]


# Service dependencies
def get_auth_service(session: AsyncSessionDep) -> AuthService:
    """Get AuthService instance with database session."""
    return AuthService(session)


def get_trade_service(session: AsyncSessionDep) -> TradeService:
    """Get TradeService instance with database session."""
    return TradeService(session)


def get_analytics_service(session: AsyncSessionDep) -> AnalyticsService:
    """Get AnalyticsService instance with database session."""
    return AnalyticsService(session)


def get_ai_service() -> AIService:
    """Get AIService instance."""
    return AIService()


# Type aliases for service dependencies
AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
TradeServiceDep = Annotated[TradeService, Depends(get_trade_service)]
AnalyticsServiceDep = Annotated[AnalyticsService, Depends(get_analytics_service)]
AIServiceDep = Annotated[AIService, Depends(get_ai_service)]


# Pagination dependencies
class PaginationParams:
    """Pagination parameters for list endpoints."""

    def __init__(
        self,
        page: int = Query(1, ge=1, description="Page number (1-based)"),
        page_size: int = Query(50, ge=1, le=100, description="Items per page"),
    ) -> None:
        self.page = page
        self.page_size = page_size
        self.skip = (page - 1) * page_size


PaginationDep = Annotated[PaginationParams, Depends()]


# Date range filter dependency
class DateRangeParams:
    """Date range filter parameters."""

    def __init__(
        self,
        date_from: str | None = Query(None, description="Start date (ISO format)"),
        date_to: str | None = Query(None, description="End date (ISO format)"),
    ) -> None:
        from datetime import datetime

        self.date_from = None
        self.date_to = None

        if date_from:
            try:
                self.date_from = datetime.fromisoformat(date_from.replace("Z", "+00:00"))
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Invalid date_from format. Use ISO 8601 format.",
                )

        if date_to:
            try:
                self.date_to = datetime.fromisoformat(date_to.replace("Z", "+00:00"))
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Invalid date_to format. Use ISO 8601 format.",
                )


DateRangeDep = Annotated[DateRangeParams, Depends()]


# Optional authentication (for endpoints that work with or without auth)
async def get_optional_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
    session: AsyncSessionDep,
) -> User | None:
    """
    Dependency to optionally get current user.

    Returns the user if authenticated, None otherwise.
    Does not raise exceptions for missing or invalid tokens.

    Args:
        credentials: HTTP Bearer credentials (optional).
        session: Async database session.

    Returns:
        User instance if authenticated, None otherwise.
    """
    if credentials is None:
        return None

    try:
        token = credentials.credentials
        payload = verify_token(token, token_type="access")

        if payload is None:
            return None

        user_id = int(payload.get("sub", 0))
        user_repo = UserRepository(session)
        user = await user_repo.get(user_id)

        if user and user.is_active:
            return user

        return None

    except Exception:
        return None


OptionalUser = Annotated[User | None, Depends(get_optional_user)]


# Request ID header dependency
def get_request_id(
    x_request_id: str | None = Header(None, alias="X-Request-ID"),
) -> str | None:
    """Get request ID from header."""
    return x_request_id


RequestIDDep = Annotated[str | None, Depends(get_request_id)]
