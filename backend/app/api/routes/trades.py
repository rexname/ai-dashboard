"""
Trades API routes.

Provides endpoints for trade CRUD operations, including:
- List trades with filtering and pagination
- Create new trades
- Get, update, and delete individual trades
- Quick update for open trades (SL/TP/notes)
- Close trade endpoint
- List open trades
"""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import (
    ActiveUser,
    AsyncSessionDep,
    PaginationDep,
    TradeServiceDep,
)
from app.core.exceptions import (
    BusinessLogicError,
    NotFoundError,
    TradeClosedError,
)
from app.core.logging import get_logger
from app.schemas.trade import (
    MarketType,
    TradeClose,
    TradeCreate,
    TradeDirection,
    TradeFilters,
    TradeListResponse,
    TradeResponse,
    TradeStatus,
    TradeUpdate,
    TradeUpdateQuick,
)

logger = get_logger(__name__)

router = APIRouter()


@router.get(
    "",
    response_model=TradeListResponse,
    summary="List trades",
    description="Get paginated list of trades with optional filters.",
)
async def list_trades(
    current_user: ActiveUser,
    trade_service: TradeServiceDep,
    pagination: PaginationDep,
    status: TradeStatus | None = Query(None, description="Filter by trade status"),
    symbol: str | None = Query(None, max_length=20, description="Filter by symbol"),
    market: MarketType | None = Query(None, description="Filter by market type"),
    direction: TradeDirection | None = Query(None, description="Filter by direction"),
    strategy_tag: str | None = Query(None, max_length=50, description="Filter by strategy"),
    date_from: datetime | None = Query(None, description="Filter from date (ISO format)"),
    date_to: datetime | None = Query(None, description="Filter to date (ISO format)"),
    result: str | None = Query(
        None,
        pattern="^(WIN|LOSS|BREAKEVEN)$",
        description="Filter by trade result",
    ),
) -> TradeListResponse:
    """
    List trades with optional filtering and pagination.

    Supports filtering by:
    - **status**: OPEN or CLOSED
    - **symbol**: Trading symbol (e.g., BTCUSDT)
    - **market**: CRYPTO, FOREX, STOCK, or COMMODITY
    - **direction**: LONG or SHORT
    - **strategy_tag**: Strategy identifier
    - **date_from/date_to**: Date range filter
    - **result**: WIN, LOSS, or BREAKEVEN

    Returns paginated results with total count.
    """
    filters = TradeFilters(
        status=status,
        symbol=symbol,
        market=market,
        direction=direction,
        strategy_tag=strategy_tag,
        date_from=date_from,
        date_to=date_to,
        result=result,
    )

    result = await trade_service.get_trades(
        user_id=current_user.id,
        filters=filters
        if any([status, symbol, market, direction, strategy_tag, date_from, date_to, result])
        else None,
        page=pagination.page,
        page_size=pagination.page_size,
    )

    return result


@router.post(
    "",
    response_model=TradeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create trade",
    description="Create a new trade entry.",
)
async def create_trade(
    data: TradeCreate,
    current_user: ActiveUser,
    trade_service: TradeServiceDep,
) -> TradeResponse:
    """
    Create a new trade.

    Required fields:
    - **symbol**: Trading symbol (e.g., BTCUSDT, AAPL)
    - **market**: Market type (CRYPTO, FOREX, STOCK, COMMODITY)
    - **direction**: LONG or SHORT
    - **entry_price**: Entry price
    - **size**: Position size/quantity

    Optional fields:
    - **leverage**: Leverage multiplier (default: 1)
    - **fees**: Trading fees (default: 0)
    - **stop_loss**: Stop loss price
    - **take_profit**: Take profit price
    - **strategy_tag**: Strategy identifier
    - **setup_type**: Setup type description
    - **timeframe**: Trading timeframe (e.g., 1H, 4H, 1D)
    - **notes**: Trade notes
    - **emotion_tag**: Emotional state tag
    - **screenshot_url**: URL to trade screenshot
    """
    trade = await trade_service.create_trade(
        user_id=current_user.id,
        data=data,
    )
    logger.info("Trade created", trade_id=trade.id, user_id=current_user.id)
    return trade


@router.get(
    "/open",
    response_model=list[TradeResponse],
    summary="List open trades",
    description="Get all currently open trades.",
)
async def list_open_trades(
    current_user: ActiveUser,
    trade_service: TradeServiceDep,
) -> list[TradeResponse]:
    """
    Get all open trades.

    Returns a list of trades with status OPEN, ordered by open date descending.
    Use this endpoint for the Open Trades panel.
    """
    return await trade_service.get_open_trades(current_user.id)


@router.get(
    "/symbols",
    response_model=list[str],
    summary="List traded symbols",
    description="Get list of unique symbols traded by the user.",
)
async def list_symbols(
    current_user: ActiveUser,
    trade_service: TradeServiceDep,
) -> list[str]:
    """
    Get unique symbols.

    Returns a list of all unique symbols the user has traded.
    Useful for filter dropdowns.
    """
    return await trade_service.get_unique_symbols(current_user.id)


@router.get(
    "/strategies",
    response_model=list[str],
    summary="List strategies",
    description="Get list of unique strategy tags used by the user.",
)
async def list_strategies(
    current_user: ActiveUser,
    trade_service: TradeServiceDep,
) -> list[str]:
    """
    Get unique strategies.

    Returns a list of all unique strategy tags the user has used.
    Useful for filter dropdowns.
    """
    return await trade_service.get_unique_strategies(current_user.id)


@router.get(
    "/setup-types",
    response_model=list[str],
    summary="List setup types",
    description="Get list of unique setup types used by the user.",
)
async def list_setup_types(
    current_user: ActiveUser,
    trade_service: TradeServiceDep,
) -> list[str]:
    """
    Get unique setup types.

    Returns a list of all unique setup types the user has used.
    Useful for filter dropdowns.
    """
    return await trade_service.get_unique_setup_types(current_user.id)


@router.get(
    "/emotion-tags",
    response_model=list[str],
    summary="List emotion tags",
    description="Get list of unique emotion tags used by the user.",
)
async def list_emotion_tags(
    current_user: ActiveUser,
    trade_service: TradeServiceDep,
) -> list[str]:
    """
    Get unique emotion tags.

    Returns a list of all unique emotion tags the user has used.
    Useful for filter dropdowns.
    """
    return await trade_service.get_unique_emotion_tags(current_user.id)


@router.get(
    "/timeframes",
    response_model=list[str],
    summary="List timeframes",
    description="Get list of unique timeframes used by the user.",
)
async def list_timeframes(
    current_user: ActiveUser,
    trade_service: TradeServiceDep,
) -> list[str]:
    """
    Get unique timeframes.

    Returns a list of all unique timeframes the user has used.
    Useful for filter dropdowns.
    """
    return await trade_service.get_unique_timeframes(current_user.id)


@router.get(
    "/{trade_id}",
    response_model=TradeResponse,
    summary="Get trade",
    description="Get a specific trade by ID.",
)
async def get_trade(
    trade_id: int,
    current_user: ActiveUser,
    trade_service: TradeServiceDep,
) -> TradeResponse:
    """
    Get a trade by ID.

    Returns the trade details if it exists and belongs to the current user.
    """
    try:
        return await trade_service.get_trade(
            trade_id=trade_id,
            user_id=current_user.id,
        )
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.message,
        )


@router.put(
    "/{trade_id}",
    response_model=TradeResponse,
    summary="Update trade",
    description="Update an existing trade.",
)
async def update_trade(
    trade_id: int,
    data: TradeUpdate,
    current_user: ActiveUser,
    trade_service: TradeServiceDep,
) -> TradeResponse:
    """
    Update a trade.

    All fields are optional. Only provided fields will be updated.

    Note: Certain fields (entry_price, exit_price, size, leverage, direction)
    cannot be modified on closed trades.
    """
    try:
        return await trade_service.update_trade(
            trade_id=trade_id,
            user_id=current_user.id,
            data=data,
        )
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.message,
        )
    except TradeClosedError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=e.message,
        )


@router.patch(
    "/{trade_id}/quick",
    response_model=TradeResponse,
    summary="Quick update trade",
    description="Quick update for open trades (stop loss, take profit, notes).",
)
async def quick_update_trade(
    trade_id: int,
    data: TradeUpdateQuick,
    current_user: ActiveUser,
    trade_service: TradeServiceDep,
) -> TradeResponse:
    """
    Quick update for open trades.

    Allows updating only:
    - **stop_loss**: Stop loss price
    - **take_profit**: Take profit price
    - **notes**: Trade notes

    This endpoint is optimized for the Open Trades panel where users
    need to quickly adjust SL/TP levels.
    """
    try:
        return await trade_service.quick_update_trade(
            trade_id=trade_id,
            user_id=current_user.id,
            data=data,
        )
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.message,
        )
    except BusinessLogicError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=e.message,
        )


@router.post(
    "/{trade_id}/close",
    response_model=TradeResponse,
    summary="Close trade",
    description="Close an open trade with exit price.",
)
async def close_trade(
    trade_id: int,
    data: TradeClose,
    current_user: ActiveUser,
    trade_service: TradeServiceDep,
) -> TradeResponse:
    """
    Close an open trade.

    Required fields:
    - **exit_price**: Exit price

    Optional fields:
    - **date_close**: Close date (defaults to now)
    - **fees**: Additional closing fees
    - **notes**: Closing notes (appended to existing notes)

    PnL and PnL percentage are automatically calculated.
    """
    try:
        return await trade_service.close_trade(
            trade_id=trade_id,
            user_id=current_user.id,
            data=data,
        )
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.message,
        )
    except TradeClosedError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=e.message,
        )


@router.delete(
    "/{trade_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete trade",
    description="Soft delete a trade.",
)
async def delete_trade(
    trade_id: int,
    current_user: ActiveUser,
    trade_service: TradeServiceDep,
) -> None:
    """
    Delete a trade (soft delete).

    The trade is marked as deleted but not removed from the database.
    This allows for potential recovery and maintains data integrity.
    """
    try:
        await trade_service.delete_trade(
            trade_id=trade_id,
            user_id=current_user.id,
        )
        logger.info("Trade deleted", trade_id=trade_id, user_id=current_user.id)
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.message,
        )
