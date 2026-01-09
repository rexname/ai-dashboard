"""
Authentication API routes.

Provides endpoints for user registration, login, token refresh,
and user profile management.
"""

from fastapi import APIRouter, BackgroundTasks, HTTPException, status

from app.api.deps import (
    ActiveUser,
    AsyncSessionDep,
    AuthServiceDep,
    CurrentUser,
)
from app.core.exceptions import (
    AlreadyExistsError,
    AuthenticationError,
    InvalidCredentialsError,
    InvalidTokenError,
    NotFoundError,
)
from app.core.logging import get_logger
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    LoginResponse,
    LogoutResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
    RegisterRequest,
    RegisterResponse,
)
from app.schemas.user import UserResponse, UserUpdate

logger = get_logger(__name__)

router = APIRouter()


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register new user",
    description="Create a new user account with email and password.",
)
async def register(
    data: RegisterRequest,
    auth_service: AuthServiceDep,
) -> RegisterResponse:
    """
    Register a new user.

    - **email**: Valid email address (must be unique)
    - **username**: Username (alphanumeric, 3-100 chars, must be unique)
    - **password**: Password (minimum 8 characters)
    - **full_name**: Optional full name

    Returns the created user info and a success message.
    """
    try:
        result = await auth_service.register(data)
        logger.info("User registered successfully", email=data.email)
        return result

    except AlreadyExistsError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=e.message,
        )


@router.post(
    "/login",
    response_model=LoginResponse,
    summary="User login",
    description="Authenticate user using email or username and return JWT tokens.",
)
async def login(
    data: LoginRequest,
    auth_service: AuthServiceDep,
) -> LoginResponse:
    """
    Authenticate user and get access tokens.


    - **login**: User's email or username
    - **password**: User's password


    Returns access token, refresh token, and user info.
    """
    try:
        result = await auth_service.login(data)
        logger.info("User logged in", user_id=result.user.id)
        return result

    except InvalidCredentialsError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    except AuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=e.message,
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.post(
    "/refresh",
    response_model=RefreshTokenResponse,
    summary="Refresh access token",
    description="Get new access and refresh tokens using a valid refresh token.",
)
async def refresh_token(
    data: RefreshTokenRequest,
    auth_service: AuthServiceDep,
) -> RefreshTokenResponse:
    """
    Refresh access token.

    - **refresh_token**: Valid refresh token from login

    Returns new access and refresh tokens.
    """
    try:
        result = await auth_service.refresh_token(data)
        logger.debug("Token refreshed")
        return result

    except InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    except NotFoundError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    except AuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=e.message,
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.post(
    "/logout",
    response_model=LogoutResponse,
    summary="User logout",
    description="Logout current user (client should discard tokens).",
)
async def logout(
    current_user: CurrentUser,
) -> LogoutResponse:
    """
    Logout the current user.

    This endpoint doesn't invalidate tokens server-side (stateless JWT).
    The client should discard the tokens.

    For enhanced security, implement token blacklisting with Redis.
    """
    logger.info("User logged out", user_id=current_user.id)
    return LogoutResponse(
        message="Successfully logged out",
        success=True,
    )


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user",
    description="Get the current authenticated user's profile.",
)
async def get_me(
    current_user: CurrentUser,
) -> UserResponse:
    """
    Get current user profile.

    Returns the authenticated user's profile information.
    """
    return UserResponse.model_validate(current_user)


@router.put(
    "/me",
    response_model=UserResponse,
    summary="Update current user",
    description="Update the current user's profile information.",
)
async def update_me(
    data: UserUpdate,
    current_user: ActiveUser,
    auth_service: AuthServiceDep,
) -> UserResponse:
    """
    Update current user's profile.

    All fields are optional. Only provided fields will be updated.

    - **email**: New email address (must be unique)
    - **username**: New username (must be unique)
    - **full_name**: New full name
    """
    try:
        updated_user = await auth_service.update_user_profile(
            user_id=current_user.id,
            email=data.email,
            username=data.username,
            full_name=data.full_name,
        )
        logger.info("User profile updated", user_id=current_user.id)
        return UserResponse.model_validate(updated_user)

    except AlreadyExistsError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=e.message,
        )

    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.message,
        )


@router.post(
    "/change-password",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Change password",
    description="Change the current user's password.",
)
async def change_password(
    data: ChangePasswordRequest,
    current_user: ActiveUser,
    auth_service: AuthServiceDep,
) -> None:
    """
    Change current user's password.

    - **current_password**: Current password for verification
    - **new_password**: New password (minimum 8 characters)
    """
    try:
        await auth_service.change_password(
            user_id=current_user.id,
            current_password=data.current_password,
            new_password=data.new_password,
        )
        logger.info("Password changed", user_id=current_user.id)

    except InvalidCredentialsError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.message,
        )
