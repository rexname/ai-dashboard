"""
User repository for database operations.

Provides data access methods for User entities with
async SQLAlchemy operations.
"""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.base import BaseRepository
from app.schemas.user import UserCreate, UserUpdate


class UserRepository(BaseRepository[User, UserCreate, UserUpdate]):
    """
    Repository for User entity database operations.

    Extends BaseRepository with user-specific queries and operations.
    """

    def __init__(self, session: AsyncSession) -> None:
        """
        Initialize user repository.

        Args:
            session: Async database session.
        """
        super().__init__(User, session)

    async def get_by_email(self, email: str) -> User | None:
        """
        Get user by email address.

        Args:
            email: The email address to search for.

        Returns:
            User instance if found, None otherwise.
        """
        result = await self.session.execute(select(User).where(User.email == email.lower()))
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> User | None:
        """
        Get user by username.

        Args:
            username: The username to search for.

        Returns:
            User instance if found, None otherwise.
        """
        result = await self.session.execute(select(User).where(User.username == username))
        return result.scalar_one_or_none()

    async def get_by_email_or_username(self, email: str, username: str) -> User | None:
        """
        Get user by email or username.

        Args:
            email: The email address to search for.
            username: The username to search for.

        Returns:
            User instance if found by either field, None otherwise.
        """
        result = await self.session.execute(
            select(User).where((User.email == email.lower()) | (User.username == username))
        )
        return result.scalar_one_or_none()

    async def email_exists(self, email: str) -> bool:
        """
        Check if email is already registered.

        Args:
            email: The email address to check.

        Returns:
            True if email exists, False otherwise.
        """
        return await self.exists_by_field("email", email.lower())

    async def username_exists(self, username: str) -> bool:
        """
        Check if username is already taken.

        Args:
            username: The username to check.

        Returns:
            True if username exists, False otherwise.
        """
        return await self.exists_by_field("username", username)

    async def create_user(
        self,
        email: str,
        username: str,
        hashed_password: str,
        full_name: str | None = None,
    ) -> User:
        """
        Create a new user.

        Args:
            email: User's email address (will be lowercased).
            username: User's username.
            hashed_password: Pre-hashed password.
            full_name: Optional full name.

        Returns:
            The created User instance.
        """
        user = User(
            email=email.lower(),
            username=username,
            hashed_password=hashed_password,
            full_name=full_name,
            is_active=True,
            is_verified=False,
        )
        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)
        return user

    async def update_last_login(self, user_id: int) -> User | None:
        """
        Update user's last login timestamp.

        Args:
            user_id: The user's ID.

        Returns:
            Updated User instance, or None if not found.
        """
        user = await self.get(user_id)
        if user is None:
            return None

        user.last_login = datetime.now(timezone.utc)
        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)
        return user

    async def update_password(self, user_id: int, hashed_password: str) -> User | None:
        """
        Update user's password.

        Args:
            user_id: The user's ID.
            hashed_password: The new hashed password.

        Returns:
            Updated User instance, or None if not found.
        """
        user = await self.get(user_id)
        if user is None:
            return None

        user.hashed_password = hashed_password
        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)
        return user

    async def verify_user(self, user_id: int) -> User | None:
        """
        Mark user as verified.

        Args:
            user_id: The user's ID.

        Returns:
            Updated User instance, or None if not found.
        """
        user = await self.get(user_id)
        if user is None:
            return None

        user.is_verified = True
        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)
        return user

    async def deactivate_user(self, user_id: int) -> User | None:
        """
        Deactivate a user account.

        Args:
            user_id: The user's ID.

        Returns:
            Updated User instance, or None if not found.
        """
        user = await self.get(user_id)
        if user is None:
            return None

        user.is_active = False
        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)
        return user

    async def activate_user(self, user_id: int) -> User | None:
        """
        Activate a user account.

        Args:
            user_id: The user's ID.

        Returns:
            Updated User instance, or None if not found.
        """
        user = await self.get(user_id)
        if user is None:
            return None

        user.is_active = True
        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)
        return user

    async def get_active_users(
        self,
        skip: int = 0,
        limit: int = 100,
    ) -> list[User]:
        """
        Get all active users with pagination.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records to return.

        Returns:
            List of active User instances.
        """
        result = await self.session.execute(
            select(User)
            .where(User.is_active == True)
            .order_by(User.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def search_users(
        self,
        query: str,
        skip: int = 0,
        limit: int = 20,
    ) -> list[User]:
        """
        Search users by username or email.

        Args:
            query: Search query string.
            skip: Number of records to skip.
            limit: Maximum number of records to return.

        Returns:
            List of matching User instances.
        """
        search_pattern = f"%{query}%"
        result = await self.session.execute(
            select(User)
            .where(
                (User.username.ilike(search_pattern))
                | (User.email.ilike(search_pattern))
                | (User.full_name.ilike(search_pattern))
            )
            .order_by(User.username)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())
