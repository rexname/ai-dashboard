"""
Pydantic schemas for authentication operations.

Defines request/response models for login, registration, and token management.
"""

from datetime import datetime

from pydantic import AliasChoices, BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    """Schema for user registration request."""

    email: EmailStr = Field(description="User's email address")
    username: str = Field(
        min_length=3,
        max_length=100,
        pattern=r"^[a-zA-Z0-9_-]+$",
        description="Username (alphanumeric, underscore, hyphen only)",
    )
    password: str = Field(
        min_length=8,
        max_length=128,
        description="Password (minimum 8 characters)",
    )
    full_name: str | None = Field(
        default=None,
        max_length=255,
        description="User's full name (optional)",
    )


class RegisterResponse(BaseModel):
    """Schema for user registration response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    username: str
    full_name: str | None = None
    is_active: bool
    is_verified: bool
    created_at: datetime
    message: str = "Registration successful"


class LoginRequest(BaseModel):
    """Schema for login request."""

    login: str = Field(
        validation_alias=AliasChoices("login", "email", "username"),
        description="User's email or username",
    )
    password: str = Field(
        min_length=1,
        description="User's password",
    )


class LoginResponse(BaseModel):
    """Schema for login response with JWT tokens."""

    access_token: str = Field(description="JWT access token")
    refresh_token: str = Field(description="JWT refresh token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(description="Access token expiration time in seconds")
    user: "UserInfo"


class UserInfo(BaseModel):
    """Minimal user information returned with login."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    username: str
    full_name: str | None = None


class RefreshTokenRequest(BaseModel):
    """Schema for token refresh request."""

    refresh_token: str = Field(description="Valid refresh token")


class RefreshTokenResponse(BaseModel):
    """Schema for token refresh response."""

    access_token: str = Field(description="New JWT access token")
    refresh_token: str = Field(description="New JWT refresh token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(description="Access token expiration time in seconds")


class TokenPayload(BaseModel):
    """Schema for decoded JWT token payload."""

    sub: str = Field(description="Subject (user ID)")
    exp: int = Field(description="Expiration timestamp")
    iat: int = Field(description="Issued at timestamp")
    type: str = Field(description="Token type (access or refresh)")


class TokenValidationResponse(BaseModel):
    """Schema for token validation response."""

    valid: bool
    user_id: int | None = None
    message: str | None = None


class PasswordResetRequest(BaseModel):
    """Schema for password reset request."""

    email: EmailStr = Field(description="User's email address")


class PasswordResetConfirm(BaseModel):
    """Schema for password reset confirmation."""

    token: str = Field(description="Password reset token")
    new_password: str = Field(
        min_length=8,
        max_length=128,
        description="New password (minimum 8 characters)",
    )


class ChangePasswordRequest(BaseModel):
    """Schema for changing password while logged in."""

    current_password: str = Field(
        min_length=1,
        description="Current password",
    )
    new_password: str = Field(
        min_length=8,
        max_length=128,
        description="New password (minimum 8 characters)",
    )


class LogoutResponse(BaseModel):
    """Schema for logout response."""

    message: str = "Successfully logged out"
    success: bool = True


# Update forward reference
LoginResponse.model_rebuild()
