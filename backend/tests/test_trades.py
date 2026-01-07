"""
Tests for trades API endpoints.

Tests CRUD operations, filtering, and trade-specific functionality.
"""

from datetime import datetime, timezone
from decimal import Decimal

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.trade import MarketType, Trade, TradeDirection, TradeStatus
from app.models.user import User


class TestTradesEndpoints:
    """Tests for /trades endpoints."""

    @pytest.mark.asyncio
    async def test_create_trade(
        self,
        client: AsyncClient,
        auth_headers: dict[str, str],
    ):
        """Test creating a new trade."""
        trade_data = {
            "symbol": "BTCUSDT",
            "market": "CRYPTO",
            "direction": "LONG",
            "entry_price": "50000.00",
            "size": "0.1",
            "leverage": "10",
            "fees": "5.00",
            "strategy_tag": "breakout",
            "stop_loss": "48000.00",
            "take_profit": "55000.00",
            "notes": "Test trade",
        }

        response = await client.post(
            "/api/v1/trades",
            json=trade_data,
            headers=auth_headers,
        )

        assert response.status_code == 201
        data = response.json()
        assert data["symbol"] == "BTCUSDT"
        assert data["market"] == "CRYPTO"
        assert data["direction"] == "LONG"
        assert data["status"] == "OPEN"
        assert data["entry_price"] == "50000.00000000"
        assert data["size"] == "0.10000000"
        assert data["strategy_tag"] == "breakout"
        assert data["id"] is not None

    @pytest.mark.asyncio
    async def test_create_trade_minimal(
        self,
        client: AsyncClient,
        auth_headers: dict[str, str],
    ):
        """Test creating a trade with minimal required fields."""
        trade_data = {
            "symbol": "AAPL",
            "market": "STOCK",
            "direction": "SHORT",
            "entry_price": "150.00",
            "size": "100",
        }

        response = await client.post(
            "/api/v1/trades",
            json=trade_data,
            headers=auth_headers,
        )

        assert response.status_code == 201
        data = response.json()
        assert data["symbol"] == "AAPL"
        assert data["market"] == "STOCK"
        assert data["direction"] == "SHORT"

    @pytest.mark.asyncio
    async def test_create_trade_unauthorized(
        self,
        client: AsyncClient,
    ):
        """Test creating a trade without authentication."""
        trade_data = {
            "symbol": "BTCUSDT",
            "market": "CRYPTO",
            "direction": "LONG",
            "entry_price": "50000.00",
            "size": "0.1",
        }

        response = await client.post(
            "/api/v1/trades",
            json=trade_data,
        )

        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_create_trade_invalid_data(
        self,
        client: AsyncClient,
        auth_headers: dict[str, str],
    ):
        """Test creating a trade with invalid data."""
        trade_data = {
            "symbol": "",  # Invalid: empty symbol
            "market": "INVALID",  # Invalid market type
            "direction": "LONG",
            "entry_price": "-100",  # Invalid: negative price
            "size": "0.1",
        }

        response = await client.post(
            "/api/v1/trades",
            json=trade_data,
            headers=auth_headers,
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_get_trade(
        self,
        client: AsyncClient,
        auth_headers: dict[str, str],
        test_trade: Trade,
    ):
        """Test getting a specific trade."""
        response = await client.get(
            f"/api/v1/trades/{test_trade.id}",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_trade.id
        assert data["symbol"] == test_trade.symbol
        assert data["direction"] == test_trade.direction.value

    @pytest.mark.asyncio
    async def test_get_trade_not_found(
        self,
        client: AsyncClient,
        auth_headers: dict[str, str],
    ):
        """Test getting a non-existent trade."""
        response = await client.get(
            "/api/v1/trades/99999",
            headers=auth_headers,
        )

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_list_trades(
        self,
        client: AsyncClient,
        auth_headers: dict[str, str],
        multiple_trades: list[Trade],
    ):
        """Test listing trades with pagination."""
        response = await client.get(
            "/api/v1/trades",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert "trades" in data
        assert "total" in data
        assert data["total"] == len(multiple_trades)
        assert len(data["trades"]) == len(multiple_trades)

    @pytest.mark.asyncio
    async def test_list_trades_with_filter(
        self,
        client: AsyncClient,
        auth_headers: dict[str, str],
        multiple_trades: list[Trade],
    ):
        """Test listing trades with symbol filter."""
        response = await client.get(
            "/api/v1/trades?symbol=BTCUSDT",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        # Check all returned trades have the filtered symbol
        for trade in data["trades"]:
            assert trade["symbol"] == "BTCUSDT"

    @pytest.mark.asyncio
    async def test_list_trades_pagination(
        self,
        client: AsyncClient,
        auth_headers: dict[str, str],
        multiple_trades: list[Trade],
    ):
        """Test listing trades with pagination."""
        response = await client.get(
            "/api/v1/trades?page=1&page_size=2",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["trades"]) == 2
        assert data["page"] == 1
        assert data["page_size"] == 2
        assert data["total_pages"] >= 1

    @pytest.mark.asyncio
    async def test_get_open_trades(
        self,
        client: AsyncClient,
        auth_headers: dict[str, str],
        test_trade: Trade,  # Open trade
        closed_trade: Trade,  # Closed trade
    ):
        """Test getting only open trades."""
        response = await client.get(
            "/api/v1/trades/open",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        # All trades should be open
        for trade in data:
            assert trade["status"] == "OPEN"

    @pytest.mark.asyncio
    async def test_update_trade(
        self,
        client: AsyncClient,
        auth_headers: dict[str, str],
        test_trade: Trade,
    ):
        """Test updating a trade."""
        update_data = {
            "notes": "Updated notes",
            "stop_loss": "47000.00",
        }

        response = await client.put(
            f"/api/v1/trades/{test_trade.id}",
            json=update_data,
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["notes"] == "Updated notes"
        assert data["stop_loss"] == "47000.00000000"

    @pytest.mark.asyncio
    async def test_quick_update_trade(
        self,
        client: AsyncClient,
        auth_headers: dict[str, str],
        test_trade: Trade,
    ):
        """Test quick update for open trades."""
        update_data = {
            "stop_loss": "46000.00",
            "take_profit": "60000.00",
            "notes": "Quick update notes",
        }

        response = await client.patch(
            f"/api/v1/trades/{test_trade.id}/quick",
            json=update_data,
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["stop_loss"] == "46000.00000000"
        assert data["take_profit"] == "60000.00000000"

    @pytest.mark.asyncio
    async def test_close_trade(
        self,
        client: AsyncClient,
        auth_headers: dict[str, str],
        test_trade: Trade,
    ):
        """Test closing a trade."""
        close_data = {
            "exit_price": "55000.00",
            "notes": "Trade closed with profit",
        }

        response = await client.post(
            f"/api/v1/trades/{test_trade.id}/close",
            json=close_data,
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "CLOSED"
        assert data["exit_price"] == "55000.00000000"
        assert data["pnl"] is not None
        assert data["pnl_percent"] is not None

    @pytest.mark.asyncio
    async def test_close_already_closed_trade(
        self,
        client: AsyncClient,
        auth_headers: dict[str, str],
        closed_trade: Trade,
    ):
        """Test closing an already closed trade."""
        close_data = {
            "exit_price": "3500.00",
        }

        response = await client.post(
            f"/api/v1/trades/{closed_trade.id}/close",
            json=close_data,
            headers=auth_headers,
        )

        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_delete_trade(
        self,
        client: AsyncClient,
        auth_headers: dict[str, str],
        test_trade: Trade,
    ):
        """Test deleting a trade (soft delete)."""
        response = await client.delete(
            f"/api/v1/trades/{test_trade.id}",
            headers=auth_headers,
        )

        assert response.status_code == 204

        # Verify trade is not accessible
        get_response = await client.get(
            f"/api/v1/trades/{test_trade.id}",
            headers=auth_headers,
        )
        assert get_response.status_code == 404

    @pytest.mark.asyncio
    async def test_get_symbols(
        self,
        client: AsyncClient,
        auth_headers: dict[str, str],
        multiple_trades: list[Trade],
    ):
        """Test getting unique symbols."""
        response = await client.get(
            "/api/v1/trades/symbols",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        # Should contain unique symbols from multiple_trades
        assert "BTCUSDT" in data
        assert "ETHUSDT" in data

    @pytest.mark.asyncio
    async def test_get_strategies(
        self,
        client: AsyncClient,
        auth_headers: dict[str, str],
        multiple_trades: list[Trade],
    ):
        """Test getting unique strategies."""
        response = await client.get(
            "/api/v1/trades/strategies",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


class TestTradeValidation:
    """Tests for trade validation logic."""

    @pytest.mark.asyncio
    async def test_stop_loss_validation_long(
        self,
        client: AsyncClient,
        auth_headers: dict[str, str],
    ):
        """Test stop loss validation for LONG trades."""
        # Stop loss should be below entry for LONG trades
        trade_data = {
            "symbol": "BTCUSDT",
            "market": "CRYPTO",
            "direction": "LONG",
            "entry_price": "50000.00",
            "size": "0.1",
            "stop_loss": "52000.00",  # Invalid: above entry for LONG
        }

        response = await client.post(
            "/api/v1/trades",
            json=trade_data,
            headers=auth_headers,
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_take_profit_validation_long(
        self,
        client: AsyncClient,
        auth_headers: dict[str, str],
    ):
        """Test take profit validation for LONG trades."""
        # Take profit should be above entry for LONG trades
        trade_data = {
            "symbol": "BTCUSDT",
            "market": "CRYPTO",
            "direction": "LONG",
            "entry_price": "50000.00",
            "size": "0.1",
            "take_profit": "48000.00",  # Invalid: below entry for LONG
        }

        response = await client.post(
            "/api/v1/trades",
            json=trade_data,
            headers=auth_headers,
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_stop_loss_validation_short(
        self,
        client: AsyncClient,
        auth_headers: dict[str, str],
    ):
        """Test stop loss validation for SHORT trades."""
        # Stop loss should be above entry for SHORT trades
        trade_data = {
            "symbol": "BTCUSDT",
            "market": "CRYPTO",
            "direction": "SHORT",
            "entry_price": "50000.00",
            "size": "0.1",
            "stop_loss": "48000.00",  # Invalid: below entry for SHORT
        }

        response = await client.post(
            "/api/v1/trades",
            json=trade_data,
            headers=auth_headers,
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_symbol_normalization(
        self,
        client: AsyncClient,
        auth_headers: dict[str, str],
    ):
        """Test that symbol is normalized to uppercase."""
        trade_data = {
            "symbol": "btcusdt",  # lowercase
            "market": "CRYPTO",
            "direction": "LONG",
            "entry_price": "50000.00",
            "size": "0.1",
        }

        response = await client.post(
            "/api/v1/trades",
            json=trade_data,
            headers=auth_headers,
        )

        assert response.status_code == 201
        data = response.json()
        assert data["symbol"] == "BTCUSDT"  # Should be uppercase


class TestTradePnLCalculation:
    """Tests for PnL calculation."""

    @pytest.mark.asyncio
    async def test_pnl_calculation_long_profit(
        self,
        client: AsyncClient,
        auth_headers: dict[str, str],
    ):
        """Test PnL calculation for profitable LONG trade."""
        # Create trade
        trade_data = {
            "symbol": "BTCUSDT",
            "market": "CRYPTO",
            "direction": "LONG",
            "entry_price": "50000.00",
            "size": "1.0",
            "leverage": "10",
            "fees": "100.00",
        }

        create_response = await client.post(
            "/api/v1/trades",
            json=trade_data,
            headers=auth_headers,
        )
        trade_id = create_response.json()["id"]

        # Close trade with profit
        close_data = {
            "exit_price": "51000.00",  # $1000 profit per unit
        }

        response = await client.post(
            f"/api/v1/trades/{trade_id}/close",
            json=close_data,
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        # PnL = (51000 - 50000) * 1.0 * 10 - 100 = 10000 - 100 = 9900
        assert float(data["pnl"]) == 9900.0

    @pytest.mark.asyncio
    async def test_pnl_calculation_short_profit(
        self,
        client: AsyncClient,
        auth_headers: dict[str, str],
    ):
        """Test PnL calculation for profitable SHORT trade."""
        # Create SHORT trade
        trade_data = {
            "symbol": "ETHUSDT",
            "market": "CRYPTO",
            "direction": "SHORT",
            "entry_price": "3000.00",
            "size": "10.0",
            "leverage": "5",
            "fees": "50.00",
        }

        create_response = await client.post(
            "/api/v1/trades",
            json=trade_data,
            headers=auth_headers,
        )
        trade_id = create_response.json()["id"]

        # Close trade with profit (price went down)
        close_data = {
            "exit_price": "2800.00",  # $200 profit per unit
        }

        response = await client.post(
            f"/api/v1/trades/{trade_id}/close",
            json=close_data,
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        # PnL = (3000 - 2800) * 10.0 * 5 - 50 = 10000 - 50 = 9950
        assert float(data["pnl"]) == 9950.0
