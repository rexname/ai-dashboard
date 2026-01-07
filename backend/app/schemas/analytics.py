"""
Pydantic schemas for analytics and reporting.

Defines response models for dashboard statistics, charts data,
calendar views, and performance metrics.
"""

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class WinRateDataPoint(BaseModel):
    """Data point for winrate chart (time series)."""

    date: date
    win_rate: Decimal = Field(ge=0, le=100, description="Win rate percentage")
    total_trades: int = Field(ge=0, description="Total trades in period")
    winning_trades: int = Field(ge=0, description="Winning trades in period")


class PnLDataPoint(BaseModel):
    """Data point for cumulative PnL chart."""

    date: date
    pnl: Decimal = Field(description="PnL for the period")
    cumulative_pnl: Decimal = Field(description="Cumulative PnL up to this date")
    trade_count: int = Field(ge=0, description="Number of trades")


class SymbolDistribution(BaseModel):
    """Distribution of trades by symbol."""

    symbol: str
    count: int = Field(ge=0, description="Number of trades")
    percentage: Decimal = Field(ge=0, le=100, description="Percentage of total")
    total_pnl: Decimal = Field(description="Total PnL for this symbol")
    win_rate: Decimal = Field(ge=0, le=100, description="Win rate for this symbol")


class MarketDistribution(BaseModel):
    """Distribution of trades by market type."""

    market: str
    count: int = Field(ge=0, description="Number of trades")
    percentage: Decimal = Field(ge=0, le=100, description="Percentage of total")
    total_pnl: Decimal = Field(description="Total PnL for this market")


class StrategyPerformance(BaseModel):
    """Performance metrics by strategy."""

    strategy_tag: str
    total_trades: int = Field(ge=0)
    winning_trades: int = Field(ge=0)
    losing_trades: int = Field(ge=0)
    win_rate: Decimal = Field(ge=0, le=100)
    total_pnl: Decimal
    average_pnl: Decimal
    average_rr: Decimal | None = None


class DirectionPerformance(BaseModel):
    """Performance metrics by trade direction."""

    direction: str  # LONG or SHORT
    total_trades: int = Field(ge=0)
    winning_trades: int = Field(ge=0)
    win_rate: Decimal = Field(ge=0, le=100)
    total_pnl: Decimal
    average_pnl: Decimal


class TimeframePerformance(BaseModel):
    """Performance metrics by timeframe."""

    timeframe: str
    total_trades: int = Field(ge=0)
    win_rate: Decimal = Field(ge=0, le=100)
    total_pnl: Decimal


class DrawdownData(BaseModel):
    """Drawdown analysis data."""

    max_drawdown: Decimal = Field(description="Maximum drawdown percentage")
    max_drawdown_amount: Decimal = Field(description="Maximum drawdown in currency")
    current_drawdown: Decimal = Field(description="Current drawdown percentage")
    peak_equity: Decimal = Field(description="Peak equity value")
    trough_equity: Decimal = Field(description="Lowest equity during drawdown")
    recovery_trades: int | None = Field(
        default=None, description="Number of trades to recover from max drawdown"
    )


class AnalyticsSummary(BaseModel):
    """Comprehensive analytics summary for the dashboard."""

    # Overall statistics
    total_trades: int = Field(default=0, ge=0)
    open_trades: int = Field(default=0, ge=0)
    closed_trades: int = Field(default=0, ge=0)

    # Win/Loss breakdown
    winning_trades: int = Field(default=0, ge=0)
    losing_trades: int = Field(default=0, ge=0)
    breakeven_trades: int = Field(default=0, ge=0)

    # Performance metrics
    win_rate: Decimal = Field(default=Decimal("0.0"), ge=0, le=100)
    loss_rate: Decimal = Field(default=Decimal("0.0"), ge=0, le=100)

    # PnL metrics
    total_pnl: Decimal = Field(default=Decimal("0.0"))
    average_pnl: Decimal = Field(default=Decimal("0.0"))
    average_pnl_percent: Decimal = Field(default=Decimal("0.0"))

    # Win/Loss analysis
    average_win: Decimal = Field(default=Decimal("0.0"))
    average_loss: Decimal = Field(default=Decimal("0.0"))
    largest_win: Decimal = Field(default=Decimal("0.0"))
    largest_loss: Decimal = Field(default=Decimal("0.0"))

    # Risk metrics
    profit_factor: Decimal | None = Field(default=None)
    average_rr: Decimal | None = Field(default=None)
    max_drawdown: Decimal = Field(default=Decimal("0.0"))
    max_drawdown_percent: Decimal = Field(default=Decimal("0.0"))

    # Streak data
    current_streak: int = Field(default=0, description="Current win/loss streak (positive=wins)")
    max_win_streak: int = Field(default=0, ge=0)
    max_loss_streak: int = Field(default=0, ge=0)

    # Time-based metrics
    average_trade_duration_hours: Decimal | None = Field(default=None)
    trades_this_week: int = Field(default=0, ge=0)
    trades_this_month: int = Field(default=0, ge=0)
    pnl_this_week: Decimal = Field(default=Decimal("0.0"))
    pnl_this_month: Decimal = Field(default=Decimal("0.0"))

    # Period comparison
    period_start: date | None = None
    period_end: date | None = None


class CalendarTrade(BaseModel):
    """Simplified trade info for calendar display."""

    id: int
    symbol: str
    direction: str
    status: str
    pnl: Decimal | None = None
    pnl_percent: Decimal | None = None
    result: str | None = None  # WIN, LOSS, BREAKEVEN, or None for open


class CalendarDay(BaseModel):
    """Calendar day with trades and summary."""

    date: date
    trades: list[CalendarTrade] = Field(default_factory=list)
    trade_count: int = Field(default=0, ge=0)
    winning_trades: int = Field(default=0, ge=0)
    losing_trades: int = Field(default=0, ge=0)
    total_pnl: Decimal = Field(default=Decimal("0.0"))
    day_result: str | None = None  # PROFIT, LOSS, BREAKEVEN, or None


class CalendarResponse(BaseModel):
    """Calendar view response for a month."""

    year: int
    month: int
    days: list[CalendarDay]
    monthly_pnl: Decimal = Field(default=Decimal("0.0"))
    monthly_trades: int = Field(default=0, ge=0)
    monthly_win_rate: Decimal = Field(default=Decimal("0.0"), ge=0, le=100)
    profitable_days: int = Field(default=0, ge=0)
    losing_days: int = Field(default=0, ge=0)


class CalendarFilters(BaseModel):
    """Filters for calendar view."""

    year: int = Field(ge=2000, le=2100)
    month: int = Field(ge=1, le=12)
    symbol: str | None = None
    strategy_tag: str | None = None


class AnalyticsFilters(BaseModel):
    """Filters for analytics queries."""

    date_from: datetime | None = None
    date_to: datetime | None = None
    symbol: str | None = None
    market: str | None = None
    strategy_tag: str | None = None
    direction: str | None = None
    status: str | None = None


class WinRateChartResponse(BaseModel):
    """Response for winrate chart data."""

    data: list[WinRateDataPoint]
    overall_win_rate: Decimal = Field(ge=0, le=100)
    period_start: date | None = None
    period_end: date | None = None


class PnLChartResponse(BaseModel):
    """Response for PnL chart data."""

    data: list[PnLDataPoint]
    total_pnl: Decimal
    period_start: date | None = None
    period_end: date | None = None


class DistributionChartResponse(BaseModel):
    """Response for symbol/market distribution charts."""

    symbol_distribution: list[SymbolDistribution]
    market_distribution: list[MarketDistribution]
    total_trades: int


class PerformanceBreakdown(BaseModel):
    """Detailed performance breakdown response."""

    by_strategy: list[StrategyPerformance]
    by_direction: list[DirectionPerformance]
    by_timeframe: list[TimeframePerformance]
    drawdown: DrawdownData | None = None


class DashboardData(BaseModel):
    """Combined dashboard data for single API call."""

    summary: AnalyticsSummary
    win_rate_chart: list[WinRateDataPoint]
    pnl_chart: list[PnLDataPoint]
    symbol_distribution: list[SymbolDistribution]
    recent_trades: list[CalendarTrade]
    open_trades_count: int
