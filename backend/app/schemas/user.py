"""
Pydantic schemas for User entities.

Defines request/response models for user-related operations including
authentication, registration, and profile management.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserBase(BaseModel):
    """Base schema with common user fields."""

    email: EmailStr
    username: str = Field(
        min_length=3,
        max_length=100,
        pattern=r"^[a-zA-Z0-9_-]+$",
        description="Username (alphanumeric, underscore, hyphen)",
    )
    full_name: str | None = Field(
        default=None,
        max_length=255,
        description="User's full name",
    )


class UserCreate(UserBase):
    """Schema for user registration."""

    password: str = Field(
        min_length=8,
        max_length=128,
        description="Password (minimum 8 characters)",
    )


class UserUpdate(BaseModel):
    """Schema for updating user profile."""

    email: EmailStr | None = None
    username: str | None = Field(
        default=None,
        min_length=3,
        max_length=100,
        pattern=r"^[a-zA-Z0-9_-]+$",
    )
    full_name: str | None = Field(
        default=None,
        max_length=255,
    )


class UserPasswordUpdate(BaseModel):
    """Schema for password update."""

    current_password: str = Field(
        min_length=1,
        description="Current password",
    )
    new_password: str = Field(
        min_length=8,
        max_length=128,
        description="New password (minimum 8 characters)",
    )


class UserResponse(UserBase):
    """Schema for user response (excludes sensitive data)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    is_active: bool
    is_verified: bool
    created_at: datetime
    updated_at: datetime
    last_login: datetime | None = None


class UserInDB(UserResponse):
    """Schema for user with hashed password (internal use only)."""

    hashed_password: str


# Authentication schemas
class LoginRequest(BaseModel):
    """Schema for login request."""

    email: EmailStr
    password: str = Field(min_length=1)


class TokenResponse(BaseModel):
    """Schema for JWT token response."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = Field(description="Access token expiration time in seconds")


class TokenPayload(BaseModel):
    """Schema for decoded JWT token payload."""

    sub: str
    exp: int
    iat: int
    type: str


class RefreshTokenRequest(BaseModel):
    """Schema for token refresh request."""

    refresh_token: str


class MessageResponse(BaseModel):
    """Generic message response."""

    message: str
    success: bool = True
