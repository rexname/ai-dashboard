"""
Pydantic schemas for Trade entities.

Defines request/response models for trade-related operations including
CRUD operations, filtering, and analytics.
"""

from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class TradeStatus(str, Enum):
    """Trade status enumeration."""

    OPEN = "OPEN"
    CLOSED = "CLOSED"


class MarketType(str, Enum):
    """Market type enumeration."""

    CRYPTO = "CRYPTO"
    FOREX = "FOREX"
    STOCK = "STOCK"
    COMMODITY = "COMMODITY"


class TradeDirection(str, Enum):
    """Trade direction enumeration."""

    LONG = "LONG"
    SHORT = "SHORT"


class TradeBase(BaseModel):
    """Base schema with common trade fields."""

    symbol: str = Field(
        min_length=1,
        max_length=20,
        description="Trading symbol (e.g., BTCUSDT, AAPL)",
    )
    market: MarketType = Field(description="Market type")
    direction: TradeDirection = Field(description="Trade direction (LONG/SHORT)")
    entry_price: Decimal = Field(gt=0, description="Entry price")
    size: Decimal = Field(gt=0, description="Position size/quantity")
    leverage: Decimal | None = Field(
        default=Decimal("1.0"),
        ge=1,
        le=200,
        description="Leverage multiplier",
    )
    fees: Decimal = Field(
        default=Decimal("0.0"),
        ge=0,
        description="Trading fees",
    )
    strategy_tag: str | None = Field(
        default=None,
        max_length=50,
        description="Strategy identifier",
    )
    setup_type: str | None = Field(
        default=None,
        max_length=50,
        description="Setup type (e.g., breakout, pullback)",
    )
    timeframe: str | None = Field(
        default=None,
        max_length=20,
        description="Trading timeframe (e.g., 1H, 4H, 1D)",
    )
    notes: str | None = Field(
        default=None,
        max_length=5000,
        description="Trade notes and analysis",
    )
    screenshot_url: str | None = Field(
        default=None,
        max_length=500,
        description="URL to trade screenshot",
    )
    emotion_tag: str | None = Field(
        default=None,
        max_length=50,
        description="Emotional state during trade",
    )
    risk_reward_ratio: Decimal | None = Field(
        default=None,
        ge=0,
        description="Risk/Reward ratio",
    )
    stop_loss: Decimal | None = Field(
        default=None,
        gt=0,
        description="Stop loss price",
    )
    take_profit: Decimal | None = Field(
        default=None,
        gt=0,
        description="Take profit price",
    )

    @field_validator("symbol")
    @classmethod
    def symbol_uppercase(cls, v: str) -> str:
        """Normalize symbol to uppercase."""
        return v.upper().strip()

    @field_validator("strategy_tag", "setup_type", "timeframe", "emotion_tag")
    @classmethod
    def normalize_tags(cls, v: str | None) -> str | None:
        """Normalize tags by stripping whitespace."""
        if v is not None:
            return v.strip()
        return v


class TradeCreate(TradeBase):
    """Schema for creating a new trade."""

    date_open: datetime = Field(
        default_factory=datetime.utcnow,
        description="Trade open date/time",
    )

    @model_validator(mode="after")
    def validate_stop_loss_take_profit(self) -> "TradeCreate":
        """Validate stop loss and take profit levels."""
        if self.stop_loss is not None and self.direction == TradeDirection.LONG:
            if self.stop_loss >= self.entry_price:
                raise ValueError("Stop loss must be below entry price for LONG trades")

        if self.stop_loss is not None and self.direction == TradeDirection.SHORT:
            if self.stop_loss <= self.entry_price:
                raise ValueError("Stop loss must be above entry price for SHORT trades")

        if self.take_profit is not None and self.direction == TradeDirection.LONG:
            if self.take_profit <= self.entry_price:
                raise ValueError("Take profit must be above entry price for LONG trades")

        if self.take_profit is not None and self.direction == TradeDirection.SHORT:
            if self.take_profit >= self.entry_price:
                raise ValueError("Take profit must be below entry price for SHORT trades")

        return self


class TradeUpdate(BaseModel):
    """Schema for updating an existing trade (partial update)."""

    symbol: str | None = Field(default=None, min_length=1, max_length=20)
    market: MarketType | None = None
    direction: TradeDirection | None = None
    entry_price: Decimal | None = Field(default=None, gt=0)
    exit_price: Decimal | None = Field(default=None, gt=0)
    size: Decimal | None = Field(default=None, gt=0)
    leverage: Decimal | None = Field(default=None, ge=1, le=200)
    fees: Decimal | None = Field(default=None, ge=0)
    strategy_tag: str | None = Field(default=None, max_length=50)
    setup_type: str | None = Field(default=None, max_length=50)
    timeframe: str | None = Field(default=None, max_length=20)
    notes: str | None = Field(default=None, max_length=5000)
    screenshot_url: str | None = Field(default=None, max_length=500)
    emotion_tag: str | None = Field(default=None, max_length=50)
    risk_reward_ratio: Decimal | None = Field(default=None, ge=0)
    stop_loss: Decimal | None = Field(default=None, gt=0)
    take_profit: Decimal | None = Field(default=None, gt=0)
    date_open: datetime | None = None
    date_close: datetime | None = None
    status: TradeStatus | None = None

    @field_validator("symbol")
    @classmethod
    def symbol_uppercase(cls, v: str | None) -> str | None:
        """Normalize symbol to uppercase."""
        if v is not None:
            return v.upper().strip()
        return v


class TradeUpdateQuick(BaseModel):
    """Schema for quick updates on open trades (SL/TP/notes only)."""

    stop_loss: Decimal | None = Field(default=None, gt=0)
    take_profit: Decimal | None = Field(default=None, gt=0)
    notes: str | None = Field(default=None, max_length=5000)


class TradeClose(BaseModel):
    """Schema for closing a trade."""

    exit_price: Decimal = Field(gt=0, description="Exit price")
    date_close: datetime = Field(
        default_factory=datetime.utcnow,
        description="Trade close date/time",
    )
    fees: Decimal | None = Field(default=None, ge=0, description="Additional closing fees")
    notes: str | None = Field(default=None, max_length=5000, description="Closing notes")


class TradeResponse(TradeBase):
    """Schema for trade response (full trade data)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    status: TradeStatus
    date_open: datetime
    date_close: datetime | None = None
    exit_price: Decimal | None = None
    pnl: Decimal | None = None
    pnl_percent: Decimal | None = None
    ai_insight: str | None = None
    created_at: datetime
    updated_at: datetime

    @property
    def trade_result(self) -> str | None:
        """Get trade result string."""
        if self.pnl is None:
            return None
        if self.pnl > 0:
            return "WIN"
        elif self.pnl < 0:
            return "LOSS"
        return "BREAKEVEN"


class TradeInDB(TradeResponse):
    """Schema for trade in database (internal use)."""

    is_deleted: bool = False


class TradeFilters(BaseModel):
    """Schema for filtering trades."""

    status: TradeStatus | None = None
    symbol: str | None = Field(default=None, max_length=20)
    market: MarketType | None = None
    direction: TradeDirection | None = None
    strategy_tag: str | None = Field(default=None, max_length=50)
    date_from: datetime | None = None
    date_to: datetime | None = None
    min_pnl: Decimal | None = None
    max_pnl: Decimal | None = None
    result: str | None = Field(
        default=None,
        pattern="^(WIN|LOSS|BREAKEVEN)$",
        description="Filter by trade result",
    )

    @field_validator("symbol")
    @classmethod
    def symbol_uppercase(cls, v: str | None) -> str | None:
        """Normalize symbol to uppercase."""
        if v is not None:
            return v.upper().strip()
        return v


class TradeListResponse(BaseModel):
    """Schema for paginated trade list response."""

    trades: list[TradeResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class TradeSummary(BaseModel):
    """Schema for trade summary statistics."""

    total_trades: int = 0
    open_trades: int = 0
    closed_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    breakeven_trades: int = 0
    total_pnl: Decimal = Decimal("0.0")
    average_pnl: Decimal = Decimal("0.0")
    win_rate: Decimal = Decimal("0.0")
    average_win: Decimal = Decimal("0.0")
    average_loss: Decimal = Decimal("0.0")
    largest_win: Decimal = Decimal("0.0")
    largest_loss: Decimal = Decimal("0.0")
    profit_factor: Decimal | None = None
    average_rr: Decimal | None = None
