"""
Custom exception classes for the application.

Provides a hierarchy of exceptions for different error scenarios,
enabling consistent error handling and HTTP response generation.
"""

from typing import Any


class AppException(Exception):
    """
    Base exception class for application-specific errors.

    All custom exceptions should inherit from this class.
    """

    def __init__(
        self,
        message: str = "An error occurred",
        code: str = "APP_ERROR",
        status_code: int = 500,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)

    def to_dict(self) -> dict[str, Any]:
        """Convert exception to dictionary for JSON response."""
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "details": self.details,
            }
        }


# Authentication Exceptions
class AuthenticationError(AppException):
    """Raised when authentication fails."""

    def __init__(
        self,
        message: str = "Authentication failed",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            code="AUTHENTICATION_ERROR",
            status_code=401,
            details=details,
        )


class InvalidCredentialsError(AuthenticationError):
    """Raised when login credentials are invalid."""

    def __init__(self) -> None:
        super().__init__(message="Invalid email or password")


class TokenExpiredError(AuthenticationError):
    """Raised when a token has expired."""

    def __init__(self) -> None:
        super().__init__(message="Token has expired")


class InvalidTokenError(AuthenticationError):
    """Raised when a token is invalid."""

    def __init__(self) -> None:
        super().__init__(message="Invalid token")


# Authorization Exceptions
class AuthorizationError(AppException):
    """Raised when user is not authorized to perform an action."""

    def __init__(
        self,
        message: str = "Not authorized to perform this action",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            code="AUTHORIZATION_ERROR",
            status_code=403,
            details=details,
        )


# Resource Exceptions
class NotFoundError(AppException):
    """Raised when a requested resource is not found."""

    def __init__(
        self,
        resource: str = "Resource",
        resource_id: str | int | None = None,
    ) -> None:
        message = f"{resource} not found"
        if resource_id:
            message = f"{resource} with ID '{resource_id}' not found"
        super().__init__(
            message=message,
            code="NOT_FOUND",
            status_code=404,
            details={"resource": resource, "resource_id": resource_id},
        )


class AlreadyExistsError(AppException):
    """Raised when trying to create a resource that already exists."""

    def __init__(
        self,
        resource: str = "Resource",
        field: str | None = None,
        value: str | None = None,
    ) -> None:
        if field and value:
            message = f"{resource} with {field} '{value}' already exists"
        else:
            message = f"{resource} already exists"
        super().__init__(
            message=message,
            code="ALREADY_EXISTS",
            status_code=409,
            details={"resource": resource, "field": field, "value": value},
        )


# Validation Exceptions
class ValidationError(AppException):
    """Raised when validation fails."""

    def __init__(
        self,
        message: str = "Validation failed",
        errors: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            code="VALIDATION_ERROR",
            status_code=422,
            details={"errors": errors or []},
        )


class InvalidInputError(ValidationError):
    """Raised when input data is invalid."""

    def __init__(
        self,
        field: str,
        message: str,
    ) -> None:
        super().__init__(
            message=f"Invalid input for field '{field}': {message}",
            errors=[{"field": field, "message": message}],
        )


# Business Logic Exceptions
class BusinessLogicError(AppException):
    """Raised when business logic constraints are violated."""

    def __init__(
        self,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            code="BUSINESS_LOGIC_ERROR",
            status_code=400,
            details=details,
        )


class TradeClosedError(BusinessLogicError):
    """Raised when trying to modify a closed trade."""

    def __init__(self, trade_id: int) -> None:
        super().__init__(
            message=f"Trade {trade_id} is already closed and cannot be modified",
            details={"trade_id": trade_id},
        )


class InsufficientDataError(BusinessLogicError):
    """Raised when there's not enough data to perform an operation."""

    def __init__(self, message: str = "Insufficient data for this operation") -> None:
        super().__init__(message=message)


# External Service Exceptions
class ExternalServiceError(AppException):
    """Raised when an external service call fails."""

    def __init__(
        self,
        service: str,
        message: str = "External service error",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=f"{service}: {message}",
            code="EXTERNAL_SERVICE_ERROR",
            status_code=502,
            details={"service": service, **(details or {})},
        )


class AIServiceError(ExternalServiceError):
    """Raised when AI service fails."""

    def __init__(
        self,
        message: str = "AI service unavailable",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            service="AI Service",
            message=message,
            details=details,
        )


class AIServiceDisabledError(AIServiceError):
    """Raised when AI service is disabled."""

    def __init__(self) -> None:
        super().__init__(message="AI service is disabled")


# Rate Limiting Exceptions
class RateLimitExceededError(AppException):
    """Raised when rate limit is exceeded."""

    def __init__(
        self,
        retry_after: int | None = None,
    ) -> None:
        details = {}
        if retry_after:
            details["retry_after"] = retry_after
        super().__init__(
            message="Rate limit exceeded. Please try again later.",
            code="RATE_LIMIT_EXCEEDED",
            status_code=429,
            details=details,
        )


# Database Exceptions
class DatabaseError(AppException):
    """Raised when a database operation fails."""

    def __init__(
        self,
        message: str = "Database operation failed",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            code="DATABASE_ERROR",
            status_code=500,
            details=details,
        )
