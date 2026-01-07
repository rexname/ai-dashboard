"""
Pytest configuration and fixtures for testing.

Provides async database session fixtures, test client, and
helper functions for creating test data.
"""

import asyncio
from collections.abc import AsyncGenerator, Generator
from typing import Any

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.core.database import Base, get_async_session
from app.core.security import create_access_token, get_password_hash
from app.main import app
from app.models.trade import MarketType, Trade, TradeDirection, TradeStatus
from app.models.user import User

# Test database URL - use a separate test database
TEST_DATABASE_URL = settings.async_database_url.replace("/trading_journal", "/trading_journal_test")

# Create test engine with NullPool for testing
test_engine = create_async_engine(
    TEST_DATABASE_URL,
    poolclass=NullPool,
    echo=False,
)

# Test session factory
test_session_factory = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Create a fresh database session for each test.

    Creates all tables before the test and drops them after.
    """
    # Create tables
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with test_session_factory() as session:
        yield session
        await session.rollback()

    # Drop tables after test
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """
    Create an async HTTP client for testing API endpoints.

    Overrides the database dependency to use the test session.
    """

    async def override_get_session() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_async_session] = override_get_session

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_user(db_session: AsyncSession) -> User:
    """Create a test user in the database."""
    user = User(
        email="test@example.com",
        username="testuser",
        hashed_password=get_password_hash("testpassword123"),
        full_name="Test User",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def test_user_token(test_user: User) -> str:
    """Create an access token for the test user."""
    return create_access_token(subject=test_user.id)


@pytest_asyncio.fixture
async def auth_headers(test_user_token: str) -> dict[str, str]:
    """Create authorization headers for authenticated requests."""
    return {"Authorization": f"Bearer {test_user_token}"}


@pytest_asyncio.fixture
async def test_trade(db_session: AsyncSession, test_user: User) -> Trade:
    """Create a test trade in the database."""
    from datetime import datetime, timezone
    from decimal import Decimal

    trade = Trade(
        user_id=test_user.id,
        date_open=datetime.now(timezone.utc),
        status=TradeStatus.OPEN,
        symbol="BTCUSDT",
        market=MarketType.CRYPTO,
        direction=TradeDirection.LONG,
        entry_price=Decimal("50000.00"),
        size=Decimal("0.1"),
        leverage=Decimal("10"),
        fees=Decimal("5.00"),
        strategy_tag="breakout",
        setup_type="support_bounce",
        timeframe="4H",
        notes="Test trade",
        stop_loss=Decimal("48000.00"),
        take_profit=Decimal("55000.00"),
        risk_reward_ratio=Decimal("2.5"),
    )
    db_session.add(trade)
    await db_session.flush()
    await db_session.refresh(trade)
    return trade


@pytest_asyncio.fixture
async def closed_trade(db_session: AsyncSession, test_user: User) -> Trade:
    """Create a closed test trade in the database."""
    from datetime import datetime, timedelta, timezone
    from decimal import Decimal

    trade = Trade(
        user_id=test_user.id,
        date_open=datetime.now(timezone.utc) - timedelta(days=1),
        date_close=datetime.now(timezone.utc),
        status=TradeStatus.CLOSED,
        symbol="ETHUSDT",
        market=MarketType.CRYPTO,
        direction=TradeDirection.LONG,
        entry_price=Decimal("3000.00"),
        exit_price=Decimal("3300.00"),
        size=Decimal("1.0"),
        leverage=Decimal("5"),
        fees=Decimal("10.00"),
        pnl=Decimal("1490.00"),  # (3300-3000)*1*5 - 10
        pnl_percent=Decimal("49.67"),
        strategy_tag="trend_follow",
        timeframe="1D",
    )
    db_session.add(trade)
    await db_session.flush()
    await db_session.refresh(trade)
    return trade


@pytest_asyncio.fixture
async def multiple_trades(db_session: AsyncSession, test_user: User) -> list[Trade]:
    """Create multiple test trades for analytics testing."""
    from datetime import datetime, timedelta, timezone
    from decimal import Decimal

    trades = []
    base_date = datetime.now(timezone.utc) - timedelta(days=30)

    trade_data = [
        # Winners
        {"symbol": "BTCUSDT", "pnl": Decimal("100.00"), "direction": TradeDirection.LONG},
        {"symbol": "BTCUSDT", "pnl": Decimal("200.00"), "direction": TradeDirection.LONG},
        {"symbol": "ETHUSDT", "pnl": Decimal("150.00"), "direction": TradeDirection.SHORT},
        # Losers
        {"symbol": "BTCUSDT", "pnl": Decimal("-50.00"), "direction": TradeDirection.LONG},
        {"symbol": "SOLUSDT", "pnl": Decimal("-75.00"), "direction": TradeDirection.SHORT},
        # Breakeven
        {"symbol": "ETHUSDT", "pnl": Decimal("0.00"), "direction": TradeDirection.LONG},
    ]

    for i, data in enumerate(trade_data):
        trade = Trade(
            user_id=test_user.id,
            date_open=base_date + timedelta(days=i),
            date_close=base_date + timedelta(days=i, hours=4),
            status=TradeStatus.CLOSED,
            symbol=data["symbol"],
            market=MarketType.CRYPTO,
            direction=data["direction"],
            entry_price=Decimal("1000.00"),
            exit_price=Decimal("1000.00") + data["pnl"],
            size=Decimal("1.0"),
            leverage=Decimal("1"),
            fees=Decimal("0.00"),
            pnl=data["pnl"],
            pnl_percent=data["pnl"] / Decimal("10"),
            strategy_tag="test_strategy",
        )
        trades.append(trade)
        db_session.add(trade)

    await db_session.flush()
    for trade in trades:
        await db_session.refresh(trade)

    return trades


# Helper functions for creating test data
def create_user_data(
    email: str = "newuser@example.com",
    username: str = "newuser",
    password: str = "password123",
    full_name: str = "New User",
) -> dict[str, Any]:
    """Create user registration data."""
    return {
        "email": email,
        "username": username,
        "password": password,
        "full_name": full_name,
    }


def create_trade_data(
    symbol: str = "BTCUSDT",
    market: str = "CRYPTO",
    direction: str = "LONG",
    entry_price: str = "50000.00",
    size: str = "0.1",
    **kwargs: Any,
) -> dict[str, Any]:
    """Create trade data for API requests."""
    data = {
        "symbol": symbol,
        "market": market,
        "direction": direction,
        "entry_price": entry_price,
        "size": size,
    }
    data.update(kwargs)
    return data
