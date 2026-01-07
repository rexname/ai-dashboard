"""
Analytics service for dashboard statistics and chart data.

Provides business logic for computing trading analytics,
generating chart data, and calendar views.
"""

from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.models.trade import TradeStatus
from app.repositories.trade_repository import TradeRepository
from app.schemas.analytics import (
    AnalyticsFilters,
    AnalyticsSummary,
    CalendarDay,
    CalendarResponse,
    CalendarTrade,
    PnLDataPoint,
    SymbolDistribution,
    WinRateDataPoint,
)

logger = get_logger(__name__)


class AnalyticsService:
    """
    Service for trading analytics and reporting.

    Computes statistics, generates chart data, and provides
    calendar views of trading activity.
    """

    def __init__(self, session: AsyncSession) -> None:
        """
        Initialize analytics service.

        Args:
            session: Async database session.
        """
        self.session = session
        self.trade_repo = TradeRepository(session)

    async def get_summary(
        self,
        user_id: int,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> AnalyticsSummary:
        """
        Get comprehensive analytics summary.

        Args:
            user_id: The user ID.
            date_from: Optional start date filter.
            date_to: Optional end date filter.

        Returns:
            AnalyticsSummary with all statistics.
        """
        logger.info("Computing analytics summary", user_id=user_id)

        # Get base stats from repository
        stats = await self.trade_repo.get_summary_stats(
            user_id=user_id,
            date_from=date_from,
            date_to=date_to,
        )

        # Calculate additional metrics
        total_trades = stats.get("total_trades", 0)
        closed_trades = stats.get("closed_trades", 0)
        winning_trades = stats.get("winning_trades", 0)
        losing_trades = stats.get("losing_trades", 0)

        # Win/Loss rate
        win_rate = Decimal("0.0")
        loss_rate = Decimal("0.0")
        if closed_trades > 0:
            win_rate = Decimal(winning_trades) / Decimal(closed_trades) * 100
            loss_rate = Decimal(losing_trades) / Decimal(closed_trades) * 100

        # Calculate max drawdown (simplified)
        max_drawdown, max_drawdown_percent = await self._calculate_max_drawdown(
            user_id, date_from, date_to
        )

        # Get streak data
        current_streak, max_win_streak, max_loss_streak = await self._calculate_streaks(
            user_id, date_from, date_to
        )

        # Get this week/month stats
        now = datetime.utcnow()
        week_start = now - timedelta(days=now.weekday())
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        week_stats = await self.trade_repo.get_summary_stats(
            user_id=user_id,
            date_from=week_start,
            date_to=now,
        )
        month_stats = await self.trade_repo.get_summary_stats(
            user_id=user_id,
            date_from=month_start,
            date_to=now,
        )

        return AnalyticsSummary(
            total_trades=total_trades,
            open_trades=stats.get("open_trades", 0),
            closed_trades=closed_trades,
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            breakeven_trades=stats.get("breakeven_trades", 0),
            win_rate=win_rate,
            loss_rate=loss_rate,
            total_pnl=stats.get("total_pnl", Decimal("0.0")),
            average_pnl=stats.get("average_pnl", Decimal("0.0")),
            average_pnl_percent=stats.get("average_pnl_percent", Decimal("0.0")),
            average_win=stats.get("average_win", Decimal("0.0")),
            average_loss=stats.get("average_loss", Decimal("0.0")),
            largest_win=stats.get("largest_win", Decimal("0.0")),
            largest_loss=stats.get("largest_loss", Decimal("0.0")),
            profit_factor=stats.get("profit_factor"),
            average_rr=stats.get("average_rr"),
            max_drawdown=max_drawdown,
            max_drawdown_percent=max_drawdown_percent,
            current_streak=current_streak,
            max_win_streak=max_win_streak,
            max_loss_streak=max_loss_streak,
            trades_this_week=week_stats.get("total_trades", 0),
            trades_this_month=month_stats.get("total_trades", 0),
            pnl_this_week=week_stats.get("total_pnl", Decimal("0.0")),
            pnl_this_month=month_stats.get("total_pnl", Decimal("0.0")),
            period_start=date_from.date() if date_from else None,
            period_end=date_to.date() if date_to else None,
        )

    async def get_winrate_chart(
        self,
        user_id: int,
        date_from: datetime,
        date_to: datetime,
    ) -> list[WinRateDataPoint]:
        """
        Get win rate chart data (daily win rates).

        Args:
            user_id: The user ID.
            date_from: Start date.
            date_to: End date.

        Returns:
            List of WinRateDataPoint for charting.
        """
        logger.info(
            "Computing winrate chart data",
            user_id=user_id,
            date_from=date_from,
            date_to=date_to,
        )

        raw_data = await self.trade_repo.get_winrate_by_date(
            user_id=user_id,
            date_from=date_from,
            date_to=date_to,
        )

        return [
            WinRateDataPoint(
                date=row["date"],
                win_rate=row["win_rate"],
                total_trades=row["total_trades"],
                winning_trades=row["winning_trades"],
            )
            for row in raw_data
        ]

    async def get_pnl_chart(
        self,
        user_id: int,
        date_from: datetime,
        date_to: datetime,
    ) -> list[PnLDataPoint]:
        """
        Get cumulative PnL chart data.

        Args:
            user_id: The user ID.
            date_from: Start date.
            date_to: End date.

        Returns:
            List of PnLDataPoint for charting.
        """
        logger.info(
            "Computing PnL chart data",
            user_id=user_id,
            date_from=date_from,
            date_to=date_to,
        )

        raw_data = await self.trade_repo.get_pnl_by_date(
            user_id=user_id,
            date_from=date_from,
            date_to=date_to,
        )

        return [
            PnLDataPoint(
                date=row["date"],
                pnl=row["pnl"],
                cumulative_pnl=row["cumulative_pnl"],
                trade_count=row["trade_count"],
            )
            for row in raw_data
        ]

    async def get_symbol_distribution(
        self,
        user_id: int,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> list[SymbolDistribution]:
        """
        Get symbol distribution data for pie chart.

        Args:
            user_id: The user ID.
            date_from: Optional start date filter.
            date_to: Optional end date filter.

        Returns:
            List of SymbolDistribution for charting.
        """
        logger.info("Computing symbol distribution", user_id=user_id)

        raw_data = await self.trade_repo.get_symbol_distribution(
            user_id=user_id,
            date_from=date_from,
            date_to=date_to,
        )

        return [
            SymbolDistribution(
                symbol=row["symbol"],
                count=row["count"],
                percentage=row["percentage"],
                total_pnl=row["total_pnl"],
                win_rate=row["win_rate"],
            )
            for row in raw_data
        ]

    async def get_calendar(
        self,
        user_id: int,
        year: int,
        month: int,
    ) -> CalendarResponse:
        """
        Get calendar view for a specific month.

        Args:
            user_id: The user ID.
            year: The year.
            month: The month (1-12).

        Returns:
            CalendarResponse with days and trades.
        """
        logger.info(
            "Computing calendar data",
            user_id=user_id,
            year=year,
            month=month,
        )

        # Get trades for the month
        trades = await self.trade_repo.get_trades_for_calendar(
            user_id=user_id,
            year=year,
            month=month,
        )

        # Group trades by date
        trades_by_date: dict[date, list[CalendarTrade]] = defaultdict(list)
        monthly_pnl = Decimal("0.0")
        monthly_trades = 0
        monthly_wins = 0
        profitable_days = 0
        losing_days = 0

        for trade in trades:
            trade_date = trade.date_open.date()

            # Determine trade result
            result = None
            if trade.pnl is not None:
                if trade.pnl > 0:
                    result = "WIN"
                elif trade.pnl < 0:
                    result = "LOSS"
                else:
                    result = "BREAKEVEN"

            calendar_trade = CalendarTrade(
                id=trade.id,
                symbol=trade.symbol,
                direction=trade.direction.value,
                status=trade.status.value,
                pnl=trade.pnl,
                pnl_percent=trade.pnl_percent,
                result=result,
            )
            trades_by_date[trade_date].append(calendar_trade)

            # Accumulate stats
            if trade.pnl is not None:
                monthly_pnl += trade.pnl
                if trade.pnl > 0:
                    monthly_wins += 1
            monthly_trades += 1

        # Build calendar days
        days: list[CalendarDay] = []
        day_pnl_totals: dict[date, Decimal] = defaultdict(Decimal)

        for trade_date, day_trades in sorted(trades_by_date.items()):
            day_pnl = Decimal("0.0")
            day_wins = 0
            day_losses = 0

            for t in day_trades:
                if t.pnl is not None:
                    day_pnl += t.pnl
                    if t.pnl > 0:
                        day_wins += 1
                    elif t.pnl < 0:
                        day_losses += 1

            # Determine day result
            day_result = None
            if day_pnl > 0:
                day_result = "PROFIT"
                profitable_days += 1
            elif day_pnl < 0:
                day_result = "LOSS"
                losing_days += 1
            elif len(day_trades) > 0 and day_pnl == 0:
                day_result = "BREAKEVEN"

            days.append(
                CalendarDay(
                    date=trade_date,
                    trades=day_trades,
                    trade_count=len(day_trades),
                    winning_trades=day_wins,
                    losing_trades=day_losses,
                    total_pnl=day_pnl,
                    day_result=day_result,
                )
            )

        # Calculate monthly win rate
        monthly_win_rate = Decimal("0.0")
        if monthly_trades > 0:
            closed_trades = sum(1 for t in trades if t.status == TradeStatus.CLOSED)
            if closed_trades > 0:
                monthly_win_rate = Decimal(monthly_wins) / Decimal(closed_trades) * 100

        return CalendarResponse(
            year=year,
            month=month,
            days=days,
            monthly_pnl=monthly_pnl,
            monthly_trades=monthly_trades,
            monthly_win_rate=monthly_win_rate,
            profitable_days=profitable_days,
            losing_days=losing_days,
        )

    async def get_filtered_analytics(
        self,
        user_id: int,
        filters: AnalyticsFilters,
    ) -> AnalyticsSummary:
        """
        Get analytics with filters applied.

        Args:
            user_id: The user ID.
            filters: Filter criteria.

        Returns:
            AnalyticsSummary with filtered data.
        """
        return await self.get_summary(
            user_id=user_id,
            date_from=filters.date_from,
            date_to=filters.date_to,
        )

    async def _calculate_max_drawdown(
        self,
        user_id: int,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> tuple[Decimal, Decimal]:
        """
        Calculate maximum drawdown from peak equity.

        Args:
            user_id: The user ID.
            date_from: Optional start date.
            date_to: Optional end date.

        Returns:
            Tuple of (max_drawdown_amount, max_drawdown_percent).
        """
        # Get all closed trades in order
        if date_from is None:
            date_from = datetime(2000, 1, 1)
        if date_to is None:
            date_to = datetime.utcnow()

        trades = await self.trade_repo.get_trades_by_date_range(
            user_id=user_id,
            date_from=date_from,
            date_to=date_to,
            status=TradeStatus.CLOSED,
        )

        if not trades:
            return Decimal("0.0"), Decimal("0.0")

        # Calculate running equity and max drawdown
        equity = Decimal("0.0")
        peak = Decimal("0.0")
        max_drawdown = Decimal("0.0")

        for trade in trades:
            if trade.pnl is not None:
                equity += trade.pnl
                if equity > peak:
                    peak = equity
                drawdown = peak - equity
                if drawdown > max_drawdown:
                    max_drawdown = drawdown

        # Calculate percentage
        max_drawdown_percent = Decimal("0.0")
        if peak > 0:
            max_drawdown_percent = (max_drawdown / peak) * 100

        return max_drawdown, max_drawdown_percent

    async def _calculate_streaks(
        self,
        user_id: int,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> tuple[int, int, int]:
        """
        Calculate win/loss streaks.

        Args:
            user_id: The user ID.
            date_from: Optional start date.
            date_to: Optional end date.

        Returns:
            Tuple of (current_streak, max_win_streak, max_loss_streak).
            current_streak is positive for wins, negative for losses.
        """
        if date_from is None:
            date_from = datetime(2000, 1, 1)
        if date_to is None:
            date_to = datetime.utcnow()

        trades = await self.trade_repo.get_trades_by_date_range(
            user_id=user_id,
            date_from=date_from,
            date_to=date_to,
            status=TradeStatus.CLOSED,
        )

        if not trades:
            return 0, 0, 0

        current_streak = 0
        max_win_streak = 0
        max_loss_streak = 0
        current_win_streak = 0
        current_loss_streak = 0

        for trade in trades:
            if trade.pnl is None:
                continue

            if trade.pnl > 0:
                # Win
                current_win_streak += 1
                current_loss_streak = 0
                if current_win_streak > max_win_streak:
                    max_win_streak = current_win_streak
            elif trade.pnl < 0:
                # Loss
                current_loss_streak += 1
                current_win_streak = 0
                if current_loss_streak > max_loss_streak:
                    max_loss_streak = current_loss_streak
            else:
                # Breakeven - reset streaks
                current_win_streak = 0
                current_loss_streak = 0

        # Current streak (positive for wins, negative for losses)
        if current_win_streak > 0:
            current_streak = current_win_streak
        elif current_loss_streak > 0:
            current_streak = -current_loss_streak

        return current_streak, max_win_streak, max_loss_streak

    async def get_unique_symbols(self, user_id: int) -> list[str]:
        """
        Get list of unique symbols for filtering.

        Args:
            user_id: The user ID.

        Returns:
            List of unique symbol strings.
        """
        return await self.trade_repo.get_unique_symbols(user_id)

    async def get_unique_strategies(self, user_id: int) -> list[str]:
        """
        Get list of unique strategies for filtering.

        Args:
            user_id: The user ID.

        Returns:
            List of unique strategy strings.
        """
        return await self.trade_repo.get_unique_strategies(user_id)
