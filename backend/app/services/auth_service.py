"""
Authentication service for user registration and login.

Handles user authentication, JWT token generation/validation,
and password verification using async operations.
"""

from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import (
    AlreadyExistsError,
    AuthenticationError,
    InvalidCredentialsError,
    InvalidTokenError,
    NotFoundError,
)
from app.core.logging import get_logger
from app.core.security import (
    create_access_token,
    create_refresh_token,
    get_password_hash,
    verify_password,
    verify_token,
)
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
    RegisterRequest,
    RegisterResponse,
    UserInfo,
)

logger = get_logger(__name__)


class AuthService:
    """
    Service for authentication operations.

    Provides methods for user registration, login, token refresh,
    and password management with async database operations.
    """

    def __init__(self, session: AsyncSession) -> None:
        """
        Initialize auth service with database session.

        Args:
            session: Async database session.
        """
        self.session = session
        self.user_repo = UserRepository(session)

    async def register(self, data: RegisterRequest) -> RegisterResponse:
        """
        Register a new user.

        Args:
            data: Registration request data.

        Returns:
            RegisterResponse with user data.

        Raises:
            AlreadyExistsError: If email or username already exists.
        """
        logger.info("Registering new user", email=data.email, username=data.username)

        # Check if email already exists
        if await self.user_repo.email_exists(data.email):
            logger.warning("Registration failed - email exists", email=data.email)
            raise AlreadyExistsError(
                resource="User",
                field="email",
                value=data.email,
            )

        # Check if username already exists
        if await self.user_repo.username_exists(data.username):
            logger.warning("Registration failed - username exists", username=data.username)
            raise AlreadyExistsError(
                resource="User",
                field="username",
                value=data.username,
            )

        # Hash password and create user
        hashed_password = get_password_hash(data.password)
        user = await self.user_repo.create_user(
            email=data.email,
            username=data.username,
            hashed_password=hashed_password,
            full_name=data.full_name,
        )

        logger.info("User registered successfully", user_id=user.id, email=user.email)

        return RegisterResponse(
            id=user.id,
            email=user.email,
            username=user.username,
            full_name=user.full_name,
            is_active=user.is_active,
            is_verified=user.is_verified,
            created_at=user.created_at,
            message="Registration successful. Please verify your email.",
        )

    async def login(self, data: LoginRequest) -> LoginResponse:
        """
        Authenticate user and return JWT tokens.

        Args:
            data: Login request with email and password.

        Returns:
            LoginResponse with access and refresh tokens.

        Raises:
            InvalidCredentialsError: If credentials are invalid.
            AuthenticationError: If account is inactive.
        """

                logger.info("Login attempt", login=data.login)

                # Determine if login is email or username
                if "@" in data.login:
                    user = await self.user_repo.get_by_email(data.login)
                else:
                    user = await self.user_repo.get_by_username(data.login)


                if user is None:

                    logger.warning("Login failed - user not found", login=data.login)
                    raise InvalidCredentialsError()


        # Verify password
        if not verify_password(data.password, user.hashed_password):
            logger.warning("Login failed - invalid password", user_id=user.id)
            raise InvalidCredentialsError()

        # Check if account is active
        if not user.is_active:
            logger.warning("Login failed - account inactive", user_id=user.id)
            raise AuthenticationError(message="Account is deactivated")

        # Update last login
        await self.user_repo.update_last_login(user.id)

        # Generate tokens
        access_token = create_access_token(subject=user.id)
        refresh_token = create_refresh_token(subject=user.id)

        logger.info("Login successful", user_id=user.id)

        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=UserInfo(
                id=user.id,
                email=user.email,
                username=user.username,
                full_name=user.full_name,
            ),
        )

    async def refresh_token(self, data: RefreshTokenRequest) -> RefreshTokenResponse:
        """
        Refresh access token using refresh token.

        Args:
            data: Refresh token request.

        Returns:
            RefreshTokenResponse with new tokens.

        Raises:
            InvalidTokenError: If refresh token is invalid.
            NotFoundError: If user no longer exists.
            AuthenticationError: If account is inactive.
        """
        logger.debug("Token refresh attempt")

        # Verify refresh token
        payload = verify_token(data.refresh_token, token_type="refresh")
        if payload is None:
            logger.warning("Token refresh failed - invalid token")
            raise InvalidTokenError()

        # Get user from token subject
        user_id = int(payload.get("sub", 0))
        user = await self.user_repo.get(user_id)

        if user is None:
            logger.warning("Token refresh failed - user not found", user_id=user_id)
            raise NotFoundError(resource="User", resource_id=user_id)

        if not user.is_active:
            logger.warning("Token refresh failed - account inactive", user_id=user_id)
            raise AuthenticationError(message="Account is deactivated")

        # Generate new tokens
        access_token = create_access_token(subject=user.id)
        new_refresh_token = create_refresh_token(subject=user.id)

        logger.info("Token refresh successful", user_id=user.id)

        return RefreshTokenResponse(
            access_token=access_token,
            refresh_token=new_refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    async def get_current_user(self, token: str) -> User:
        """
        Get current user from access token.

        Args:
            token: JWT access token.

        Returns:
            User instance.

        Raises:
            InvalidTokenError: If token is invalid.
            NotFoundError: If user doesn't exist.
            AuthenticationError: If account is inactive.
        """
        # Verify access token
        payload = verify_token(token, token_type="access")
        if payload is None:
            raise InvalidTokenError()

        # Get user
        user_id = int(payload.get("sub", 0))
        user = await self.user_repo.get(user_id)

        if user is None:
            raise NotFoundError(resource="User", resource_id=user_id)

        if not user.is_active:
            raise AuthenticationError(message="Account is deactivated")

        return user

    async def change_password(
        self,
        user_id: int,
        current_password: str,
        new_password: str,
    ) -> bool:
        """
        Change user's password.

        Args:
            user_id: The user's ID.
            current_password: Current password for verification.
            new_password: New password to set.

        Returns:
            True if password was changed successfully.

        Raises:
            NotFoundError: If user doesn't exist.
            InvalidCredentialsError: If current password is wrong.
        """
        logger.info("Password change attempt", user_id=user_id)

        user = await self.user_repo.get(user_id)
        if user is None:
            raise NotFoundError(resource="User", resource_id=user_id)

        # Verify current password
        if not verify_password(current_password, user.hashed_password):
            logger.warning("Password change failed - invalid current password", user_id=user_id)
            raise InvalidCredentialsError()

        # Hash and update new password
        hashed_password = get_password_hash(new_password)
        await self.user_repo.update_password(user_id, hashed_password)

        logger.info("Password changed successfully", user_id=user_id)
        return True

    async def validate_token(self, token: str, token_type: str = "access") -> dict | None:
        """
        Validate a token and return its payload.

        Args:
            token: The JWT token to validate.
            token_type: Expected token type ("access" or "refresh").

        Returns:
            Token payload if valid, None otherwise.
        """
        return verify_token(token, token_type)

    async def get_user_by_id(self, user_id: int) -> User | None:
        """
        Get user by ID.

        Args:
            user_id: The user's ID.

        Returns:
            User instance if found, None otherwise.
        """
        return await self.user_repo.get(user_id)

    async def update_user_profile(
        self,
        user_id: int,
        email: str | None = None,
        username: str | None = None,
        full_name: str | None = None,
    ) -> User:
        """
        Update user profile information.

        Args:
            user_id: The user's ID.
            email: New email (optional).
            username: New username (optional).
            full_name: New full name (optional).

        Returns:
            Updated User instance.

        Raises:
            NotFoundError: If user doesn't exist.
            AlreadyExistsError: If email or username already taken.
        """
        user = await self.user_repo.get(user_id)
        if user is None:
            raise NotFoundError(resource="User", resource_id=user_id)

        # Check email uniqueness if changing
        if email and email.lower() != user.email:
            if await self.user_repo.email_exists(email):
                raise AlreadyExistsError(resource="User", field="email", value=email)
            user.email = email.lower()

        # Check username uniqueness if changing
        if username and username != user.username:
            if await self.user_repo.username_exists(username):
                raise AlreadyExistsError(resource="User", field="username", value=username)
            user.username = username

        # Update full name if provided
        if full_name is not None:
            user.full_name = full_name

        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)

        logger.info("User profile updated", user_id=user_id)
        return user
