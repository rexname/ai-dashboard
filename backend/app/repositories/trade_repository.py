"""
Trade repository for database operations.

Provides data access methods for Trade entities with specific
query methods for filtering, analytics, and calendar views.
"""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import Select, and_, case, extract, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.trade import Trade, TradeDirection, TradeStatus
from app.repositories.base import BaseRepository
from app.schemas.trade import TradeCreate, TradeFilters, TradeUpdate


class TradeRepository(BaseRepository[Trade, TradeCreate, TradeUpdate]):
    """
    Repository for Trade database operations.

    Extends the base repository with trade-specific query methods
    for filtering, analytics, and calendar functionality.
    """

    def __init__(self, session: AsyncSession) -> None:
        """Initialize trade repository with database session."""
        super().__init__(Trade, session)

    async def get_by_user(
        self,
        user_id: int,
        *,
        skip: int = 0,
        limit: int = 100,
        include_deleted: bool = False,
    ) -> list[Trade]:
        """
        Get all trades for a specific user.

        Args:
            user_id: The user ID to filter by.
            skip: Number of records to skip.
            limit: Maximum number of records to return.
            include_deleted: Whether to include soft-deleted trades.

        Returns:
            List of trades for the user.
        """
        query = select(Trade).where(Trade.user_id == user_id)

        if not include_deleted:
            query = query.where(Trade.is_deleted == False)

        query = query.order_by(Trade.date_open.desc()).offset(skip).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_trade_for_user(
        self,
        trade_id: int,
        user_id: int,
        include_deleted: bool = False,
    ) -> Trade | None:
        """
        Get a specific trade ensuring it belongs to the user.

        Args:
            trade_id: The trade ID.
            user_id: The user ID for ownership check.
            include_deleted: Whether to include soft-deleted trades.

        Returns:
            The trade if found and owned by user, None otherwise.
        """
        query = select(Trade).where(
            and_(
                Trade.id == trade_id,
                Trade.user_id == user_id,
            )
        )

        if not include_deleted:
            query = query.where(Trade.is_deleted == False)

        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def get_open_trades(
        self,
        user_id: int,
        *,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Trade]:
        """
        Get all open trades for a user.

        Args:
            user_id: The user ID.
            skip: Number of records to skip.
            limit: Maximum number of records to return.

        Returns:
            List of open trades.
        """
        query = (
            select(Trade)
            .where(
                and_(
                    Trade.user_id == user_id,
                    Trade.status == TradeStatus.OPEN,
                    Trade.is_deleted == False,
                )
            )
            .order_by(Trade.date_open.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_closed_trades(
        self,
        user_id: int,
        *,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Trade]:
        """
        Get all closed trades for a user.

        Args:
            user_id: The user ID.
            skip: Number of records to skip.
            limit: Maximum number of records to return.

        Returns:
            List of closed trades.
        """
        query = (
            select(Trade)
            .where(
                and_(
                    Trade.user_id == user_id,
                    Trade.status == TradeStatus.CLOSED,
                    Trade.is_deleted == False,
                )
            )
            .order_by(Trade.date_close.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_filtered_trades(
        self,
        user_id: int,
        filters: TradeFilters,
        *,
        skip: int = 0,
        limit: int = 100,
    ) -> tuple[list[Trade], int]:
        """
        Get trades matching filter criteria with total count.

        Args:
            user_id: The user ID.
            filters: Filter criteria.
            skip: Number of records to skip.
            limit: Maximum number of records to return.

        Returns:
            Tuple of (list of trades, total count).
        """
        base_conditions = [
            Trade.user_id == user_id,
            Trade.is_deleted == False,
        ]

        # Apply filters
        if filters.status:
            base_conditions.append(Trade.status == filters.status)

        if filters.symbol:
            base_conditions.append(Trade.symbol == filters.symbol.upper())

        if filters.market:
            base_conditions.append(Trade.market == filters.market)

        if filters.direction:
            base_conditions.append(Trade.direction == filters.direction)

        if filters.strategy_tag:
            base_conditions.append(Trade.strategy_tag == filters.strategy_tag)

        if filters.date_from:
            base_conditions.append(Trade.date_open >= filters.date_from)

        if filters.date_to:
            base_conditions.append(Trade.date_open <= filters.date_to)

        if filters.min_pnl is not None:
            base_conditions.append(Trade.pnl >= filters.min_pnl)

        if filters.max_pnl is not None:
            base_conditions.append(Trade.pnl <= filters.max_pnl)

        if filters.result:
            if filters.result == "WIN":
                base_conditions.append(Trade.pnl > 0)
            elif filters.result == "LOSS":
                base_conditions.append(Trade.pnl < 0)
            elif filters.result == "BREAKEVEN":
                base_conditions.append(Trade.pnl == 0)

        where_clause = and_(*base_conditions)

        # Get total count
        count_query = select(func.count()).select_from(Trade).where(where_clause)
        count_result = await self.session.execute(count_query)
        total = count_result.scalar() or 0

        # Get paginated results
        query = (
            select(Trade)
            .where(where_clause)
            .order_by(Trade.date_open.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(query)
        trades = list(result.scalars().all())

        return trades, total

    async def get_trades_by_date_range(
        self,
        user_id: int,
        date_from: datetime,
        date_to: datetime,
        status: TradeStatus | None = None,
    ) -> list[Trade]:
        """
        Get trades within a date range.

        Args:
            user_id: The user ID.
            date_from: Start date.
            date_to: End date.
            status: Optional status filter.

        Returns:
            List of trades in the date range.
        """
        conditions = [
            Trade.user_id == user_id,
            Trade.date_open >= date_from,
            Trade.date_open <= date_to,
            Trade.is_deleted == False,
        ]

        if status:
            conditions.append(Trade.status == status)

        query = select(Trade).where(and_(*conditions)).order_by(Trade.date_open.asc())
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_trades_for_calendar(
        self,
        user_id: int,
        year: int,
        month: int,
    ) -> list[Trade]:
        """
        Get trades for a specific month (calendar view).

        Args:
            user_id: The user ID.
            year: The year.
            month: The month (1-12).

        Returns:
            List of trades in the month.
        """
        query = (
            select(Trade)
            .where(
                and_(
                    Trade.user_id == user_id,
                    extract("year", Trade.date_open) == year,
                    extract("month", Trade.date_open) == month,
                    Trade.is_deleted == False,
                )
            )
            .order_by(Trade.date_open.asc())
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_summary_stats(
        self,
        user_id: int,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> dict[str, Any]:
        """
        Get summary statistics for a user's trades.

        Args:
            user_id: The user ID.
            date_from: Optional start date filter.
            date_to: Optional end date filter.

        Returns:
            Dictionary of summary statistics.
        """
        conditions = [
            Trade.user_id == user_id,
            Trade.is_deleted == False,
        ]

        if date_from:
            conditions.append(Trade.date_open >= date_from)
        if date_to:
            conditions.append(Trade.date_open <= date_to)

        where_clause = and_(*conditions)

        # Total trades count by status
        total_query = (
            select(
                func.count().label("total"),
                func.count().filter(Trade.status == TradeStatus.OPEN).label("open_count"),
                func.count().filter(Trade.status == TradeStatus.CLOSED).label("closed_count"),
            )
            .select_from(Trade)
            .where(where_clause)
        )
        total_result = await self.session.execute(total_query)
        total_row = total_result.one()

        # Win/Loss stats for closed trades
        closed_conditions = conditions + [Trade.status == TradeStatus.CLOSED]
        closed_where = and_(*closed_conditions)

        stats_query = (
            select(
                func.count().label("closed_trades"),
                func.count().filter(Trade.pnl > 0).label("winning_trades"),
                func.count().filter(Trade.pnl < 0).label("losing_trades"),
                func.count().filter(Trade.pnl == 0).label("breakeven_trades"),
                func.coalesce(func.sum(Trade.pnl), Decimal("0")).label("total_pnl"),
                func.coalesce(func.avg(Trade.pnl), Decimal("0")).label("average_pnl"),
                func.coalesce(func.avg(Trade.pnl_percent), Decimal("0")).label(
                    "average_pnl_percent"
                ),
                func.coalesce(func.max(Trade.pnl), Decimal("0")).label("largest_win"),
                func.coalesce(func.min(Trade.pnl), Decimal("0")).label("largest_loss"),
            )
            .select_from(Trade)
            .where(closed_where)
        )
        stats_result = await self.session.execute(stats_query)
        stats_row = stats_result.one()

        # Average win and loss
        avg_win_query = (
            select(func.coalesce(func.avg(Trade.pnl), Decimal("0")))
            .select_from(Trade)
            .where(and_(closed_where, Trade.pnl > 0))
        )
        avg_win_result = await self.session.execute(avg_win_query)
        average_win = avg_win_result.scalar() or Decimal("0")

        avg_loss_query = (
            select(func.coalesce(func.avg(Trade.pnl), Decimal("0")))
            .select_from(Trade)
            .where(and_(closed_where, Trade.pnl < 0))
        )
        avg_loss_result = await self.session.execute(avg_loss_query)
        average_loss = avg_loss_result.scalar() or Decimal("0")

        # Calculate win rate
        closed_count = stats_row.closed_trades or 0
        winning_count = stats_row.winning_trades or 0
        win_rate = (
            Decimal(winning_count) / Decimal(closed_count) * 100
            if closed_count > 0
            else Decimal("0")
        )

        # Calculate profit factor
        gross_profit_query = (
            select(func.coalesce(func.sum(Trade.pnl), Decimal("0")))
            .select_from(Trade)
            .where(and_(closed_where, Trade.pnl > 0))
        )
        gross_profit_result = await self.session.execute(gross_profit_query)
        gross_profit = gross_profit_result.scalar() or Decimal("0")

        gross_loss_query = (
            select(func.coalesce(func.sum(func.abs(Trade.pnl)), Decimal("0")))
            .select_from(Trade)
            .where(and_(closed_where, Trade.pnl < 0))
        )
        gross_loss_result = await self.session.execute(gross_loss_query)
        gross_loss = gross_loss_result.scalar() or Decimal("0")

        profit_factor = gross_profit / gross_loss if gross_loss > 0 else None

        # Average R:R
        avg_rr_query = (
            select(func.avg(Trade.risk_reward_ratio))
            .select_from(Trade)
            .where(and_(closed_where, Trade.risk_reward_ratio.isnot(None)))
        )
        avg_rr_result = await self.session.execute(avg_rr_query)
        average_rr = avg_rr_result.scalar()

        return {
            "total_trades": total_row.total,
            "open_trades": total_row.open_count,
            "closed_trades": total_row.closed_count,
            "winning_trades": stats_row.winning_trades or 0,
            "losing_trades": stats_row.losing_trades or 0,
            "breakeven_trades": stats_row.breakeven_trades or 0,
            "total_pnl": stats_row.total_pnl or Decimal("0"),
            "average_pnl": stats_row.average_pnl or Decimal("0"),
            "average_pnl_percent": stats_row.average_pnl_percent or Decimal("0"),
            "average_win": average_win,
            "average_loss": average_loss,
            "largest_win": stats_row.largest_win or Decimal("0"),
            "largest_loss": stats_row.largest_loss or Decimal("0"),
            "win_rate": win_rate,
            "profit_factor": profit_factor,
            "average_rr": average_rr,
        }

    async def get_symbol_distribution(
        self,
        user_id: int,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> list[dict[str, Any]]:
        """
        Get distribution of trades by symbol.

        Args:
            user_id: The user ID.
            date_from: Optional start date filter.
            date_to: Optional end date filter.

        Returns:
            List of symbol distribution data.
        """
        conditions = [
            Trade.user_id == user_id,
            Trade.is_deleted == False,
        ]

        if date_from:
            conditions.append(Trade.date_open >= date_from)
        if date_to:
            conditions.append(Trade.date_open <= date_to)

        where_clause = and_(*conditions)

        # Get total count for percentage calculation
        total_query = select(func.count()).select_from(Trade).where(where_clause)
        total_result = await self.session.execute(total_query)
        total_trades = total_result.scalar() or 0

        if total_trades == 0:
            return []

        query = (
            select(
                Trade.symbol,
                func.count().label("count"),
                func.coalesce(func.sum(Trade.pnl), Decimal("0")).label("total_pnl"),
                func.count().filter(Trade.pnl > 0).label("winning"),
                func.count().filter(Trade.status == TradeStatus.CLOSED).label("closed"),
            )
            .where(where_clause)
            .group_by(Trade.symbol)
            .order_by(func.count().desc())
        )
        result = await self.session.execute(query)

        distribution = []
        for row in result:
            closed_count = row.closed or 0
            winning_count = row.winning or 0
            win_rate = (
                Decimal(winning_count) / Decimal(closed_count) * 100
                if closed_count > 0
                else Decimal("0")
            )
            distribution.append(
                {
                    "symbol": row.symbol,
                    "count": row.count,
                    "percentage": Decimal(row.count) / Decimal(total_trades) * 100,
                    "total_pnl": row.total_pnl,
                    "win_rate": win_rate,
                }
            )

        return distribution

    async def get_pnl_by_date(
        self,
        user_id: int,
        date_from: datetime,
        date_to: datetime,
    ) -> list[dict[str, Any]]:
        """
        Get daily PnL data for charting.

        Args:
            user_id: The user ID.
            date_from: Start date.
            date_to: End date.

        Returns:
            List of daily PnL data points.
        """
        query = (
            select(
                func.date(Trade.date_close).label("date"),
                func.coalesce(func.sum(Trade.pnl), Decimal("0")).label("pnl"),
                func.count().label("trade_count"),
            )
            .where(
                and_(
                    Trade.user_id == user_id,
                    Trade.status == TradeStatus.CLOSED,
                    Trade.date_close >= date_from,
                    Trade.date_close <= date_to,
                    Trade.is_deleted == False,
                )
            )
            .group_by(func.date(Trade.date_close))
            .order_by(func.date(Trade.date_close).asc())
        )
        result = await self.session.execute(query)

        # Calculate cumulative PnL
        data = []
        cumulative_pnl = Decimal("0")
        for row in result:
            cumulative_pnl += row.pnl or Decimal("0")
            data.append(
                {
                    "date": row.date,
                    "pnl": row.pnl,
                    "cumulative_pnl": cumulative_pnl,
                    "trade_count": row.trade_count,
                }
            )

        return data

    async def get_winrate_by_date(
        self,
        user_id: int,
        date_from: datetime,
        date_to: datetime,
    ) -> list[dict[str, Any]]:
        """
        Get daily win rate data for charting.

        Args:
            user_id: The user ID.
            date_from: Start date.
            date_to: End date.

        Returns:
            List of daily win rate data points.
        """
        query = (
            select(
                func.date(Trade.date_close).label("date"),
                func.count().label("total_trades"),
                func.count().filter(Trade.pnl > 0).label("winning_trades"),
            )
            .where(
                and_(
                    Trade.user_id == user_id,
                    Trade.status == TradeStatus.CLOSED,
                    Trade.date_close >= date_from,
                    Trade.date_close <= date_to,
                    Trade.is_deleted == False,
                )
            )
            .group_by(func.date(Trade.date_close))
            .order_by(func.date(Trade.date_close).asc())
        )
        result = await self.session.execute(query)

        data = []
        for row in result:
            total = row.total_trades or 0
            winning = row.winning_trades or 0
            win_rate = Decimal(winning) / Decimal(total) * 100 if total > 0 else Decimal("0")
            data.append(
                {
                    "date": row.date,
                    "total_trades": total,
                    "winning_trades": winning,
                    "win_rate": win_rate,
                }
            )

        return data

    async def count_user_trades(
        self,
        user_id: int,
        include_deleted: bool = False,
    ) -> int:
        """
        Count total trades for a user.

        Args:
            user_id: The user ID.
            include_deleted: Whether to include soft-deleted trades.

        Returns:
            Total trade count.
        """
        conditions = [Trade.user_id == user_id]
        if not include_deleted:
            conditions.append(Trade.is_deleted == False)

        query = select(func.count()).select_from(Trade).where(and_(*conditions))
        result = await self.session.execute(query)
        return result.scalar() or 0

    async def get_unique_symbols(self, user_id: int) -> list[str]:
        """
        Get list of unique symbols traded by user.

        Args:
            user_id: The user ID.

        Returns:
            List of unique symbol strings.
        """
        query = (
            select(Trade.symbol)
            .where(
                and_(
                    Trade.user_id == user_id,
                    Trade.is_deleted == False,
                )
            )
            .distinct()
            .order_by(Trade.symbol)
        )
        result = await self.session.execute(query)
        return [row[0] for row in result]

    async def get_unique_strategies(self, user_id: int) -> list[str]:
        """
        Get list of unique strategy tags used by user.

        Args:
            user_id: The user ID.

        Returns:
            List of unique strategy tag strings.
        """
        query = (
            select(Trade.strategy_tag)
            .where(
                and_(
                    Trade.user_id == user_id,
                    Trade.strategy_tag.isnot(None),
                    Trade.is_deleted == False,
                )
            )
            .distinct()
            .order_by(Trade.strategy_tag)
        )
        result = await self.session.execute(query)
        return [row[0] for row in result if row[0]]

    async def get_unique_timeframes(self, user_id: int) -> list[str]:
        """
        Get list of unique timeframes used by user.

        Args:
            user_id: The user ID.

        Returns:
            List of unique timeframe strings.
        """
        query = (
            select(Trade.timeframe)
            .where(
                and_(
                    Trade.user_id == user_id,
                    Trade.timeframe.isnot(None),
                    Trade.is_deleted == False,
                )
            )
            .distinct()
            .order_by(Trade.timeframe)
        )
        result = await self.session.execute(query)
        return [row[0] for row in result if row[0]]

    async def get_unique_setup_types(self, user_id: int) -> list[str]:
        """
        Get list of unique setup types used by user.

        Args:
            user_id: The user ID.

        Returns:
            List of unique setup type strings.
        """
        query = (
            select(Trade.setup_type)
            .where(
                and_(
                    Trade.user_id == user_id,
                    Trade.setup_type.isnot(None),
                    Trade.is_deleted == False,
                )
            )
            .distinct()
            .order_by(Trade.setup_type)
        )
        result = await self.session.execute(query)
        return [row[0] for row in result if row[0]]

    async def get_unique_emotion_tags(self, user_id: int) -> list[str]:
        """
        Get list of unique emotion tags used by user.

        Args:
            user_id: The user ID.

        Returns:
            List of unique emotion tag strings.
        """
        query = (
            select(Trade.emotion_tag)
            .where(
                and_(
                    Trade.user_id == user_id,
                    Trade.emotion_tag.isnot(None),
                    Trade.is_deleted == False,
                )
            )
            .distinct()
            .order_by(Trade.emotion_tag)
        )
        result = await self.session.execute(query)
        return [row[0] for row in result if row[0]]
