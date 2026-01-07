"""
Trade model for the AI Trading Journal.

Defines the Trade entity with all fields for tracking trading positions,
including computed fields for PnL calculation.
"""

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy import (
    Enum as SQLEnum,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User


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


class Trade(Base):
    """
    Trade model representing a trading position.

    Tracks all details of a trade including entry/exit prices,
    position size, PnL calculations, and AI-generated insights.
    """

    __tablename__ = "trades"

    # Primary key
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Foreign key to user
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Timestamps
    date_open: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=func.now(),
    )
    date_close: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Trade status and type
    status: Mapped[TradeStatus] = mapped_column(
        SQLEnum(TradeStatus, name="trade_status", create_type=False),
        nullable=False,
        default=TradeStatus.OPEN,
    )
    symbol: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
    )
    market: Mapped[MarketType] = mapped_column(
        SQLEnum(MarketType, name="market_type", create_type=False),
        nullable=False,
    )
    direction: Mapped[TradeDirection] = mapped_column(
        SQLEnum(TradeDirection, name="trade_direction", create_type=False),
        nullable=False,
    )

    # Position details
    entry_price: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
    )
    exit_price: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(20, 8),
        nullable=True,
    )
    size: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
    )
    leverage: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 2),
        nullable=True,
        default=Decimal("1.0"),
    )

    # PnL (computed when trade is closed)
    pnl: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(20, 8),
        nullable=True,
    )
    pnl_percent: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 4),
        nullable=True,
    )

    # Costs
    fees: Mapped[Decimal] = mapped_column(
        Numeric(20, 8),
        nullable=False,
        default=Decimal("0.0"),
    )

    # Strategy and setup
    strategy_tag: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        index=True,
    )
    setup_type: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
    )
    timeframe: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
    )

    # Notes and documentation
    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    screenshot_url: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
    )

    # AI insights
    ai_insight: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # Psychology tracking
    emotion_tag: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
    )

    # Risk management
    risk_reward_ratio: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 2),
        nullable=True,
    )
    stop_loss: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(20, 8),
        nullable=True,
    )
    take_profit: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(20, 8),
        nullable=True,
    )

    # Audit timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    # Soft delete
    is_deleted: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="trades")

    # Indexes for common query patterns
    __table_args__ = (
        Index("ix_trades_user_date", "user_id", "date_open"),
        Index("ix_trades_user_status", "user_id", "status"),
        Index("ix_trades_user_symbol_date", "user_id", "symbol", "date_open"),
        Index("ix_trades_strategy_tag", "strategy_tag"),
    )

    def calculate_pnl(self) -> tuple[Decimal, Decimal] | None:
        """
        Calculate PnL for the trade.

        Returns:
            Tuple of (pnl, pnl_percent) or None if trade is not closed.
        """
        if self.exit_price is None:
            return None

        entry = self.entry_price
        exit_price = self.exit_price
        size = self.size
        leverage = self.leverage or Decimal("1.0")
        fees = self.fees

        if self.direction == TradeDirection.LONG:
            # Long: profit when exit > entry
            price_diff = exit_price - entry
        else:
            # Short: profit when entry > exit
            price_diff = entry - exit_price

        # Calculate raw PnL
        raw_pnl = price_diff * size * leverage

        # Subtract fees
        pnl = raw_pnl - fees

        # Calculate percentage
        position_value = entry * size
        if position_value > 0:
            pnl_percent = (pnl / position_value) * Decimal("100")
        else:
            pnl_percent = Decimal("0.0")

        return pnl, pnl_percent

    def close_trade(self, exit_price: Decimal, date_close: datetime | None = None) -> None:
        """
        Close the trade with the given exit price.

        Args:
            exit_price: The exit price for the trade.
            date_close: Optional close date, defaults to now.
        """
        self.exit_price = exit_price
        self.date_close = date_close or datetime.now()
        self.status = TradeStatus.CLOSED

        # Calculate and set PnL
        pnl_result = self.calculate_pnl()
        if pnl_result:
            self.pnl, self.pnl_percent = pnl_result

    @property
    def is_winner(self) -> bool | None:
        """Check if the trade is a winner (positive PnL)."""
        if self.pnl is None:
            return None
        return self.pnl > 0

    @property
    def is_loser(self) -> bool | None:
        """Check if the trade is a loser (negative PnL)."""
        if self.pnl is None:
            return None
        return self.pnl < 0

    @property
    def is_breakeven(self) -> bool | None:
        """Check if the trade is breakeven (zero PnL)."""
        if self.pnl is None:
            return None
        return self.pnl == 0

    @property
    def trade_result(self) -> str | None:
        """Get the trade result as a string."""
        if self.pnl is None:
            return None
        if self.pnl > 0:
            return "WIN"
        elif self.pnl < 0:
            return "LOSS"
        return "BREAKEVEN"

    def __repr__(self) -> str:
        return (
            f"<Trade(id={self.id}, symbol={self.symbol}, "
            f"direction={self.direction.value}, status={self.status.value})>"
        )
