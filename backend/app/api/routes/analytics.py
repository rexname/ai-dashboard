"""
Analytics API routes.

Provides endpoints for dashboard statistics, charts data,
and performance metrics.
"""

from datetime import datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import (
    ActiveUser,
    AnalyticsServiceDep,
    DateRangeDep,
)
from app.core.logging import get_logger
from app.schemas.analytics import (
    AnalyticsFilters,
    AnalyticsSummary,
    PnLDataPoint,
    SymbolDistribution,
    WinRateDataPoint,
)

logger = get_logger(__name__)

router = APIRouter()


@router.get(
    "/summary",
    response_model=AnalyticsSummary,
    summary="Get analytics summary",
    description="Get comprehensive trading analytics summary for the dashboard.",
)
async def get_summary(
    current_user: ActiveUser,
    analytics_service: AnalyticsServiceDep,
    date_range: DateRangeDep,
) -> AnalyticsSummary:
    """
    Get analytics summary.

    Returns comprehensive trading statistics including:
    - Total, open, and closed trade counts
    - Win/loss breakdown and rates
    - PnL metrics (total, average, largest)
    - Risk metrics (profit factor, max drawdown)
    - Streak data (current, max win/loss)
    - This week/month statistics

    Optional date range filtering:
    - **date_from**: Start date (ISO format)
    - **date_to**: End date (ISO format)
    """
    return await analytics_service.get_summary(
        user_id=current_user.id,
        date_from=date_range.date_from,
        date_to=date_range.date_to,
    )


@router.get(
    "/winrate",
    response_model=list[WinRateDataPoint],
    summary="Get win rate chart data",
    description="Get daily win rate data for charting.",
)
async def get_winrate_chart(
    current_user: ActiveUser,
    analytics_service: AnalyticsServiceDep,
    days: int = Query(30, ge=7, le=365, description="Number of days to include"),
    date_from: datetime | None = Query(None, description="Start date (overrides days)"),
    date_to: datetime | None = Query(None, description="End date"),
) -> list[WinRateDataPoint]:
    """
    Get win rate chart data.

    Returns daily win rate data points for the specified period.
    Each point includes:
    - **date**: The date
    - **win_rate**: Win rate percentage for that day
    - **total_trades**: Number of trades closed that day
    - **winning_trades**: Number of winning trades

    Use **days** for relative time range, or **date_from/date_to** for absolute range.
    """
    # Determine date range
    if date_to is None:
        date_to = datetime.utcnow()

    if date_from is None:
        date_from = date_to - timedelta(days=days)

    return await analytics_service.get_winrate_chart(
        user_id=current_user.id,
        date_from=date_from,
        date_to=date_to,
    )


@router.get(
    "/pnl",
    response_model=list[PnLDataPoint],
    summary="Get PnL chart data",
    description="Get cumulative PnL data for charting.",
)
async def get_pnl_chart(
    current_user: ActiveUser,
    analytics_service: AnalyticsServiceDep,
    days: int = Query(30, ge=7, le=365, description="Number of days to include"),
    date_from: datetime | None = Query(None, description="Start date (overrides days)"),
    date_to: datetime | None = Query(None, description="End date"),
) -> list[PnLDataPoint]:
    """
    Get PnL chart data.

    Returns daily PnL data points for the specified period.
    Each point includes:
    - **date**: The date
    - **pnl**: PnL for that day
    - **cumulative_pnl**: Running total PnL up to that date
    - **trade_count**: Number of trades closed that day

    Use **days** for relative time range, or **date_from/date_to** for absolute range.
    """
    # Determine date range
    if date_to is None:
        date_to = datetime.utcnow()

    if date_from is None:
        date_from = date_to - timedelta(days=days)

    return await analytics_service.get_pnl_chart(
        user_id=current_user.id,
        date_from=date_from,
        date_to=date_to,
    )


@router.get(
    "/distribution",
    response_model=list[SymbolDistribution],
    summary="Get symbol distribution",
    description="Get distribution of trades by symbol for pie chart.",
)
async def get_symbol_distribution(
    current_user: ActiveUser,
    analytics_service: AnalyticsServiceDep,
    date_range: DateRangeDep,
) -> list[SymbolDistribution]:
    """
    Get symbol distribution.

    Returns distribution of trades across different symbols.
    Each entry includes:
    - **symbol**: The trading symbol
    - **count**: Number of trades
    - **percentage**: Percentage of total trades
    - **total_pnl**: Total PnL for this symbol
    - **win_rate**: Win rate for this symbol

    Useful for pie charts showing trading focus.
    """
    return await analytics_service.get_symbol_distribution(
        user_id=current_user.id,
        date_from=date_range.date_from,
        date_to=date_range.date_to,
    )


@router.get(
    "/symbols",
    response_model=list[str],
    summary="Get unique symbols",
    description="Get list of unique symbols for filter dropdowns.",
)
async def get_unique_symbols(
    current_user: ActiveUser,
    analytics_service: AnalyticsServiceDep,
) -> list[str]:
    """
    Get unique symbols.

    Returns a list of all unique symbols the user has traded.
    Useful for populating filter dropdowns.
    """
    return await analytics_service.get_unique_symbols(current_user.id)


@router.get(
    "/strategies",
    response_model=list[str],
    summary="Get unique strategies",
    description="Get list of unique strategy tags for filter dropdowns.",
)
async def get_unique_strategies(
    current_user: ActiveUser,
    analytics_service: AnalyticsServiceDep,
) -> list[str]:
    """
    Get unique strategies.

    Returns a list of all unique strategy tags the user has used.
    Useful for populating filter dropdowns.
    """
    return await analytics_service.get_unique_strategies(current_user.id)


@router.post(
    "/filtered",
    response_model=AnalyticsSummary,
    summary="Get filtered analytics",
    description="Get analytics with advanced filters.",
)
async def get_filtered_analytics(
    filters: AnalyticsFilters,
    current_user: ActiveUser,
    analytics_service: AnalyticsServiceDep,
) -> AnalyticsSummary:
    """
    Get analytics with filters.

    Accepts a filter object with:
    - **date_from**: Start date
    - **date_to**: End date
    - **symbol**: Filter by symbol
    - **market**: Filter by market type
    - **strategy_tag**: Filter by strategy
    - **direction**: Filter by direction (LONG/SHORT)
    - **status**: Filter by status (OPEN/CLOSED)

    Returns analytics summary for matching trades.
    """
    return await analytics_service.get_filtered_analytics(
        user_id=current_user.id,
        filters=filters,
    )
