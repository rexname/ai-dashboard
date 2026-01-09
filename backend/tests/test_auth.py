"""
Tests for authentication endpoints.

Tests cover user registration, login, token refresh, and user profile operations.
"""

from httpx import AsyncClient

from app.core.security import create_access_token, create_refresh_token
from app.models.user import User


class TestRegister:
    """Tests for POST /api/v1/auth/register endpoint."""

    async def test_register_success(self, client: AsyncClient) -> None:
        """Test successful user registration."""
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "newuser@example.com",
                "username": "newuser",
                "password": "securepassword123",
                "full_name": "New User",
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "newuser@example.com"
        assert data["username"] == "newuser"
        assert data["full_name"] == "New User"
        assert data["is_active"] is True
        assert "id" in data
        assert "password" not in data
        assert "hashed_password" not in data

    async def test_register_duplicate_email(self, client: AsyncClient, test_user: User) -> None:
        """Test registration with existing email fails."""
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": test_user.email,
                "username": "differentuser",
                "password": "password123",
            },
        )
        assert response.status_code == 409
        assert "already exists" in response.json()["detail"].lower()

    async def test_register_duplicate_username(self, client: AsyncClient, test_user: User) -> None:
        """Test registration with existing username fails."""
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "different@example.com",
                "username": test_user.username,
                "password": "password123",
            },
        )
        assert response.status_code == 409
        assert "already exists" in response.json()["detail"].lower()

    async def test_register_invalid_email(self, client: AsyncClient) -> None:
        """Test registration with invalid email format fails."""
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "not-an-email",
                "username": "validuser",
                "password": "password123",
            },
        )
        assert response.status_code == 422

    async def test_register_short_password(self, client: AsyncClient) -> None:
        """Test registration with short password fails."""
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "user@example.com",
                "username": "validuser",
                "password": "short",
            },
        )
        assert response.status_code == 422

    async def test_register_invalid_username(self, client: AsyncClient) -> None:
        """Test registration with invalid username format fails."""
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "user@example.com",
                "username": "invalid user!",  # Contains space and special char
                "password": "password123",
            },
        )
        assert response.status_code == 422


class TestLogin:
    """Tests for POST /api/v1/auth/login endpoint."""

    async def test_login_success(self, client: AsyncClient, test_user: User) -> None:
        """Test successful login returns tokens."""
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user.email,
                "password": "testpassword123",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        assert "expires_in" in data
        assert data["user"]["email"] == test_user.email
        assert data["user"]["id"] == test_user.id

    async def test_login_success_with_username(
        self, client: AsyncClient, test_user: User
    ) -> None:
        """Test successful login accepts username."""
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "username": test_user.username,
                "password": "testpassword123",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["user"]["username"] == test_user.username

    async def test_login_wrong_password(self, client: AsyncClient, test_user: User) -> None:
        """Test login with wrong password fails."""
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user.email,
                "password": "wrongpassword",
            },
        )
        assert response.status_code == 401
        assert "invalid" in response.json()["detail"].lower()

    async def test_login_nonexistent_user(self, client: AsyncClient) -> None:
        """Test login with non-existent email fails."""
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": "nonexistent@example.com",
                "password": "password123",
            },
        )
        assert response.status_code == 401

    async def test_login_inactive_user(
        self, client: AsyncClient, db_session, test_user: User
    ) -> None:
        """Test login with inactive user fails."""
        # Deactivate user
        test_user.is_active = False
        db_session.add(test_user)
        await db_session.flush()

        response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user.email,
                "password": "testpassword123",
            },
        )
        assert response.status_code == 401
        assert "deactivated" in response.json()["detail"].lower()


class TestRefreshToken:
    """Tests for POST /api/v1/auth/refresh endpoint."""

    async def test_refresh_success(self, client: AsyncClient, test_user: User) -> None:
        """Test successful token refresh."""
        refresh_token = create_refresh_token(subject=test_user.id)

        response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"

    async def test_refresh_invalid_token(self, client: AsyncClient) -> None:
        """Test refresh with invalid token fails."""
        response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": "invalid.token.here"},
        )
        assert response.status_code == 401

    async def test_refresh_with_access_token(self, client: AsyncClient, test_user: User) -> None:
        """Test refresh with access token (wrong type) fails."""
        access_token = create_access_token(subject=test_user.id)

        response = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": access_token},
        )
        assert response.status_code == 401


class TestGetCurrentUser:
    """Tests for GET /api/v1/auth/me endpoint."""

    async def test_get_me_success(
        self, client: AsyncClient, test_user: User, auth_headers: dict[str, str]
    ) -> None:
        """Test getting current user profile."""
        response = await client.get("/api/v1/auth/me", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == test_user.email
        assert data["username"] == test_user.username
        assert data["id"] == test_user.id
        assert "hashed_password" not in data

    async def test_get_me_no_auth(self, client: AsyncClient) -> None:
        """Test getting profile without authentication fails."""
        response = await client.get("/api/v1/auth/me")
        assert response.status_code == 401

    async def test_get_me_invalid_token(self, client: AsyncClient) -> None:
        """Test getting profile with invalid token fails."""
        response = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer invalid.token"},
        )
        assert response.status_code == 401


class TestUpdateProfile:
    """Tests for PUT /api/v1/auth/me endpoint."""

    async def test_update_profile_success(
        self, client: AsyncClient, test_user: User, auth_headers: dict[str, str]
    ) -> None:
        """Test updating user profile."""
        response = await client.put(
            "/api/v1/auth/me",
            headers=auth_headers,
            json={"full_name": "Updated Name"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["full_name"] == "Updated Name"
        assert data["email"] == test_user.email  # Unchanged

    async def test_update_profile_change_email(
        self, client: AsyncClient, auth_headers: dict[str, str]
    ) -> None:
        """Test updating email address."""
        response = await client.put(
            "/api/v1/auth/me",
            headers=auth_headers,
            json={"email": "newemail@example.com"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "newemail@example.com"

    async def test_update_profile_duplicate_email(
        self, client: AsyncClient, db_session, auth_headers: dict[str, str]
    ) -> None:
        """Test updating to existing email fails."""
        # Create another user
        from app.core.security import get_password_hash

        other_user = User(
            email="other@example.com",
            username="otheruser",
            hashed_password=get_password_hash("password123"),
        )
        db_session.add(other_user)
        await db_session.flush()

        # Try to update to other user's email
        response = await client.put(
            "/api/v1/auth/me",
            headers=auth_headers,
            json={"email": "other@example.com"},
        )
        assert response.status_code == 409


class TestChangePassword:
    """Tests for POST /api/v1/auth/change-password endpoint."""

    async def test_change_password_success(
        self, client: AsyncClient, test_user: User, auth_headers: dict[str, str]
    ) -> None:
        """Test successful password change."""
        response = await client.post(
            "/api/v1/auth/change-password",
            headers=auth_headers,
            json={
                "current_password": "testpassword123",
                "new_password": "newpassword456",
            },
        )
        assert response.status_code == 204

        # Verify can login with new password
        login_response = await client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user.email,
                "password": "newpassword456",
            },
        )
        assert login_response.status_code == 200

    async def test_change_password_wrong_current(
        self, client: AsyncClient, auth_headers: dict[str, str]
    ) -> None:
        """Test password change with wrong current password fails."""
        response = await client.post(
            "/api/v1/auth/change-password",
            headers=auth_headers,
            json={
                "current_password": "wrongpassword",
                "new_password": "newpassword456",
            },
        )
        assert response.status_code == 400

    async def test_change_password_short_new(
        self, client: AsyncClient, auth_headers: dict[str, str]
    ) -> None:
        """Test password change with short new password fails."""
        response = await client.post(
            "/api/v1/auth/change-password",
            headers=auth_headers,
            json={
                "current_password": "testpassword123",
                "new_password": "short",
            },
        )
        assert response.status_code == 422


class TestLogout:
    """Tests for POST /api/v1/auth/logout endpoint."""

    async def test_logout_success(self, client: AsyncClient, auth_headers: dict[str, str]) -> None:
        """Test logout returns success message."""
        response = await client.post("/api/v1/auth/logout", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "logout" in data["message"].lower()

    async def test_logout_no_auth(self, client: AsyncClient) -> None:
        """Test logout without authentication fails."""
        response = await client.post("/api/v1/auth/logout")
        assert response.status_code == 401
