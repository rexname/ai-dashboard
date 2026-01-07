"""
Trade service for business logic operations.

Handles trade CRUD operations, validation, PnL calculations,
and orchestration of trade-related business logic.
"""

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    AuthorizationError,
    BusinessLogicError,
    NotFoundError,
    TradeClosedError,
)
from app.core.logging import get_logger
from app.models.trade import Trade, TradeDirection, TradeStatus
from app.repositories.trade_repository import TradeRepository
from app.schemas.trade import (
    TradeClose,
    TradeCreate,
    TradeFilters,
    TradeListResponse,
    TradeResponse,
    TradeUpdate,
    TradeUpdateQuick,
)

logger = get_logger(__name__)


class TradeService:
    """
    Service for trade operations.

    Provides methods for managing trades including CRUD operations,
    position management, and trade analysis.
    """

    def __init__(self, session: AsyncSession) -> None:
        """
        Initialize trade service.

        Args:
            session: Async database session.
        """
        self.session = session
        self.trade_repo = TradeRepository(session)

    async def create_trade(self, user_id: int, data: TradeCreate) -> TradeResponse:
        """
        Create a new trade.

        Args:
            user_id: The user's ID.
            data: Trade creation data.

        Returns:
            Created trade response.
        """
        logger.info(
            "Creating trade",
            user_id=user_id,
            symbol=data.symbol,
            direction=data.direction.value,
        )

        # Calculate risk/reward ratio if stop loss and take profit are provided
        risk_reward_ratio = self._calculate_rr_ratio(
            entry_price=data.entry_price,
            stop_loss=data.stop_loss,
            take_profit=data.take_profit,
            direction=data.direction,
        )

        # Create trade entity
        trade = Trade(
            user_id=user_id,
            date_open=data.date_open or datetime.now(timezone.utc),
            status=TradeStatus.OPEN,
            symbol=data.symbol.upper(),
            market=data.market,
            direction=data.direction,
            entry_price=data.entry_price,
            size=data.size,
            leverage=data.leverage or Decimal("1.0"),
            fees=data.fees,
            strategy_tag=data.strategy_tag,
            setup_type=data.setup_type,
            timeframe=data.timeframe,
            notes=data.notes,
            screenshot_url=data.screenshot_url,
            emotion_tag=data.emotion_tag,
            risk_reward_ratio=risk_reward_ratio or data.risk_reward_ratio,
            stop_loss=data.stop_loss,
            take_profit=data.take_profit,
        )

        self.session.add(trade)
        await self.session.flush()
        await self.session.refresh(trade)

        logger.info("Trade created", trade_id=trade.id, symbol=trade.symbol)
        return TradeResponse.model_validate(trade)

    async def get_trade(self, trade_id: int, user_id: int) -> TradeResponse:
        """
        Get a trade by ID.

        Args:
            trade_id: The trade ID.
            user_id: The user's ID for ownership verification.

        Returns:
            Trade response.

        Raises:
            NotFoundError: If trade not found.
        """
        trade = await self.trade_repo.get_trade_for_user(trade_id, user_id)
        if trade is None:
            raise NotFoundError(resource="Trade", resource_id=trade_id)

        return TradeResponse.model_validate(trade)

    async def get_trades(
        self,
        user_id: int,
        filters: TradeFilters | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> TradeListResponse:
        """
        Get paginated list of trades with optional filters.

        Args:
            user_id: The user's ID.
            filters: Optional filter criteria.
            page: Page number (1-based).
            page_size: Number of items per page.

        Returns:
            Paginated trade list response.
        """
        skip = (page - 1) * page_size

        if filters:
            trades, total = await self.trade_repo.get_filtered_trades(
                user_id=user_id,
                filters=filters,
                skip=skip,
                limit=page_size,
            )
        else:
            trades = await self.trade_repo.get_by_user(
                user_id=user_id,
                skip=skip,
                limit=page_size,
            )
            total = await self.trade_repo.count_user_trades(user_id)

        total_pages = (total + page_size - 1) // page_size if total > 0 else 1

        return TradeListResponse(
            trades=[TradeResponse.model_validate(t) for t in trades],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    async def get_open_trades(self, user_id: int) -> list[TradeResponse]:
        """
        Get all open trades for a user.

        Args:
            user_id: The user's ID.

        Returns:
            List of open trades.
        """
        trades = await self.trade_repo.get_open_trades(user_id)
        return [TradeResponse.model_validate(t) for t in trades]

    async def update_trade(
        self,
        trade_id: int,
        user_id: int,
        data: TradeUpdate,
    ) -> TradeResponse:
        """
        Update a trade.

        Args:
            trade_id: The trade ID.
            user_id: The user's ID.
            data: Update data.

        Returns:
            Updated trade response.

        Raises:
            NotFoundError: If trade not found.
            TradeClosedError: If trying to update critical fields on closed trade.
        """
        trade = await self.trade_repo.get_trade_for_user(trade_id, user_id)
        if trade is None:
            raise NotFoundError(resource="Trade", resource_id=trade_id)

        # Check if trade is closed and trying to modify critical fields
        if trade.status == TradeStatus.CLOSED:
            critical_fields = {"entry_price", "exit_price", "size", "leverage", "direction"}
            update_data = data.model_dump(exclude_unset=True)
            modified_critical = set(update_data.keys()) & critical_fields

            if modified_critical:
                raise TradeClosedError(trade_id)

        # Apply updates
        update_data = data.model_dump(exclude_unset=True)

        # Normalize symbol if provided
        if "symbol" in update_data and update_data["symbol"]:
            update_data["symbol"] = update_data["symbol"].upper()

        # Handle trade closing if exit_price is set
        if "exit_price" in update_data and update_data["exit_price"] is not None:
            if trade.status == TradeStatus.OPEN:
                trade.exit_price = update_data["exit_price"]
                trade.date_close = update_data.get("date_close") or datetime.now(timezone.utc)
                trade.status = TradeStatus.CLOSED

                # Calculate PnL
                pnl, pnl_percent = self._calculate_pnl(
                    entry_price=trade.entry_price,
                    exit_price=trade.exit_price,
                    size=trade.size,
                    leverage=trade.leverage or Decimal("1.0"),
                    fees=trade.fees,
                    direction=trade.direction,
                )
                trade.pnl = pnl
                trade.pnl_percent = pnl_percent

                # Remove these from update_data as we've handled them
                update_data.pop("exit_price", None)
                update_data.pop("date_close", None)
                update_data.pop("status", None)

        # Apply remaining updates
        for field, value in update_data.items():
            if hasattr(trade, field):
                setattr(trade, field, value)

        # Recalculate R:R if relevant fields changed
        if any(f in update_data for f in ["entry_price", "stop_loss", "take_profit"]):
            rr = self._calculate_rr_ratio(
                entry_price=trade.entry_price,
                stop_loss=trade.stop_loss,
                take_profit=trade.take_profit,
                direction=trade.direction,
            )
            if rr is not None:
                trade.risk_reward_ratio = rr

        self.session.add(trade)
        await self.session.flush()
        await self.session.refresh(trade)

        logger.info("Trade updated", trade_id=trade_id)
        return TradeResponse.model_validate(trade)

    async def quick_update_trade(
        self,
        trade_id: int,
        user_id: int,
        data: TradeUpdateQuick,
    ) -> TradeResponse:
        """
        Quick update for open trades (SL/TP/notes only).

        Args:
            trade_id: The trade ID.
            user_id: The user's ID.
            data: Quick update data.

        Returns:
            Updated trade response.

        Raises:
            NotFoundError: If trade not found.
            BusinessLogicError: If trade is not open.
        """
        trade = await self.trade_repo.get_trade_for_user(trade_id, user_id)
        if trade is None:
            raise NotFoundError(resource="Trade", resource_id=trade_id)

        if trade.status != TradeStatus.OPEN:
            raise BusinessLogicError(message="Quick update is only available for open trades")

        update_data = data.model_dump(exclude_unset=True)

        for field, value in update_data.items():
            if hasattr(trade, field):
                setattr(trade, field, value)

        # Recalculate R:R if SL or TP changed
        if "stop_loss" in update_data or "take_profit" in update_data:
            rr = self._calculate_rr_ratio(
                entry_price=trade.entry_price,
                stop_loss=trade.stop_loss,
                take_profit=trade.take_profit,
                direction=trade.direction,
            )
            if rr is not None:
                trade.risk_reward_ratio = rr

        self.session.add(trade)
        await self.session.flush()
        await self.session.refresh(trade)

        logger.info("Trade quick updated", trade_id=trade_id)
        return TradeResponse.model_validate(trade)

    async def close_trade(
        self,
        trade_id: int,
        user_id: int,
        data: TradeClose,
    ) -> TradeResponse:
        """
        Close an open trade.

        Args:
            trade_id: The trade ID.
            user_id: The user's ID.
            data: Trade close data.

        Returns:
            Closed trade response.

        Raises:
            NotFoundError: If trade not found.
            TradeClosedError: If trade is already closed.
        """
        trade = await self.trade_repo.get_trade_for_user(trade_id, user_id)
        if trade is None:
            raise NotFoundError(resource="Trade", resource_id=trade_id)

        if trade.status == TradeStatus.CLOSED:
            raise TradeClosedError(trade_id)

        # Set exit details
        trade.exit_price = data.exit_price
        trade.date_close = data.date_close or datetime.now(timezone.utc)
        trade.status = TradeStatus.CLOSED

        # Add closing fees if provided
        if data.fees is not None:
            trade.fees = trade.fees + data.fees

        # Add closing notes if provided
        if data.notes:
            if trade.notes:
                trade.notes = f"{trade.notes}\n\n[Close Notes]\n{data.notes}"
            else:
                trade.notes = f"[Close Notes]\n{data.notes}"

        # Calculate PnL
        pnl, pnl_percent = self._calculate_pnl(
            entry_price=trade.entry_price,
            exit_price=trade.exit_price,
            size=trade.size,
            leverage=trade.leverage or Decimal("1.0"),
            fees=trade.fees,
            direction=trade.direction,
        )
        trade.pnl = pnl
        trade.pnl_percent = pnl_percent

        self.session.add(trade)
        await self.session.flush()
        await self.session.refresh(trade)

        logger.info(
            "Trade closed",
            trade_id=trade_id,
            pnl=str(pnl),
            pnl_percent=str(pnl_percent),
        )
        return TradeResponse.model_validate(trade)

    async def delete_trade(self, trade_id: int, user_id: int) -> bool:
        """
        Soft delete a trade.

        Args:
            trade_id: The trade ID.
            user_id: The user's ID.

        Returns:
            True if deleted successfully.

        Raises:
            NotFoundError: If trade not found.
        """
        trade = await self.trade_repo.get_trade_for_user(trade_id, user_id)
        if trade is None:
            raise NotFoundError(resource="Trade", resource_id=trade_id)

        trade.is_deleted = True
        self.session.add(trade)
        await self.session.flush()

        logger.info("Trade deleted", trade_id=trade_id)
        return True

    async def get_trades_for_calendar(
        self,
        user_id: int,
        year: int,
        month: int,
    ) -> list[Trade]:
        """
        Get trades for calendar view.

        Args:
            user_id: The user's ID.
            year: Year.
            month: Month (1-12).

        Returns:
            List of trades for the month.
        """
        return await self.trade_repo.get_trades_for_calendar(user_id, year, month)

    async def get_unique_symbols(self, user_id: int) -> list[str]:
        """
        Get unique symbols traded by user.

        Args:
            user_id: The user's ID.

        Returns:
            List of unique symbol strings.
        """
        return await self.trade_repo.get_unique_symbols(user_id)

    async def get_unique_strategies(self, user_id: int) -> list[str]:
        """
        Get unique strategy tags used by user.

        Args:
            user_id: The user's ID.

        Returns:
            List of unique strategy tag strings.
        """
        return await self.trade_repo.get_unique_strategies(user_id)

    async def get_unique_timeframes(self, user_id: int) -> list[str]:
        """
        Get unique timeframes used by user.

        Args:
            user_id: The user's ID.

        Returns:
            List of unique timeframe strings.
        """
        return await self.trade_repo.get_unique_timeframes(user_id)

    async def get_unique_setup_types(self, user_id: int) -> list[str]:
        """
        Get unique setup types used by user.

        Args:
            user_id: The user's ID.

        Returns:
            List of unique setup type strings.
        """
        return await self.trade_repo.get_unique_setup_types(user_id)

    async def get_unique_emotion_tags(self, user_id: int) -> list[str]:
        """
        Get unique emotion tags used by user.

        Args:
            user_id: The user's ID.

        Returns:
            List of unique emotion tag strings.
        """
        return await self.trade_repo.get_unique_emotion_tags(user_id)

    async def update_ai_insight(
        self,
        trade_id: int,
        user_id: int,
        insight: str,
    ) -> TradeResponse:
        """
        Update trade with AI-generated insight.

        Args:
            trade_id: The trade ID.
            user_id: The user's ID.
            insight: AI-generated insight text.

        Returns:
            Updated trade response.

        Raises:
            NotFoundError: If trade not found.
        """
        trade = await self.trade_repo.get_trade_for_user(trade_id, user_id)
        if trade is None:
            raise NotFoundError(resource="Trade", resource_id=trade_id)

        trade.ai_insight = insight
        self.session.add(trade)
        await self.session.flush()
        await self.session.refresh(trade)

        logger.info("Trade AI insight updated", trade_id=trade_id)
        return TradeResponse.model_validate(trade)

    def _calculate_pnl(
        self,
        entry_price: Decimal,
        exit_price: Decimal,
        size: Decimal,
        leverage: Decimal,
        fees: Decimal,
        direction: TradeDirection,
    ) -> tuple[Decimal, Decimal]:
        """
        Calculate PnL for a trade.

        Args:
            entry_price: Entry price.
            exit_price: Exit price.
            size: Position size.
            leverage: Leverage multiplier.
            fees: Total fees.
            direction: Trade direction (LONG/SHORT).

        Returns:
            Tuple of (pnl, pnl_percent).
        """
        if direction == TradeDirection.LONG:
            price_diff = exit_price - entry_price
        else:
            price_diff = entry_price - exit_price

        # Calculate raw PnL
        raw_pnl = price_diff * size * leverage

        # Subtract fees
        pnl = raw_pnl - fees

        # Calculate percentage
        position_value = entry_price * size
        if position_value > 0:
            pnl_percent = (pnl / position_value) * Decimal("100")
        else:
            pnl_percent = Decimal("0.0")

        return pnl, pnl_percent

    def _calculate_rr_ratio(
        self,
        entry_price: Decimal,
        stop_loss: Decimal | None,
        take_profit: Decimal | None,
        direction: TradeDirection,
    ) -> Decimal | None:
        """
        Calculate risk/reward ratio.

        Args:
            entry_price: Entry price.
            stop_loss: Stop loss price.
            take_profit: Take profit price.
            direction: Trade direction.

        Returns:
            Risk/reward ratio or None if cannot be calculated.
        """
        if stop_loss is None or take_profit is None:
            return None

        if direction == TradeDirection.LONG:
            risk = entry_price - stop_loss
            reward = take_profit - entry_price
        else:
            risk = stop_loss - entry_price
            reward = entry_price - take_profit

        if risk <= 0:
            return None

        return reward / risk
