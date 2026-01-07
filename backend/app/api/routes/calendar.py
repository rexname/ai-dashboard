"""
Calendar API routes.

Provides endpoints for calendar view of trades, showing
trades grouped by date with daily summaries.
"""

from datetime import datetime

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import (
    ActiveUser,
    AnalyticsServiceDep,
)
from app.core.logging import get_logger
from app.schemas.analytics import CalendarResponse

logger = get_logger(__name__)

router = APIRouter()


@router.get(
    "/trades",
    response_model=CalendarResponse,
    summary="Get calendar trades",
    description="Get trades for a specific month in calendar format.",
)
async def get_calendar_trades(
    current_user: ActiveUser,
    analytics_service: AnalyticsServiceDep,
    year: int = Query(..., ge=2000, le=2100, description="Year"),
    month: int = Query(..., ge=1, le=12, description="Month (1-12)"),
    symbol: str | None = Query(None, max_length=20, description="Filter by symbol"),
    strategy_tag: str | None = Query(None, max_length=50, description="Filter by strategy"),
) -> CalendarResponse:
    """
    Get trades for calendar view.

    Returns trades grouped by date for the specified month, along with:
    - Daily trade counts and PnL
    - Daily win/loss summary
    - Monthly totals and win rate

    Parameters:
    - **year**: Year (2000-2100)
    - **month**: Month (1-12)
    - **symbol**: Optional symbol filter
    - **strategy_tag**: Optional strategy filter

    Each day includes:
    - List of trades with basic info
    - Trade count
    - Winning/losing trade counts
    - Total PnL for the day
    - Day result (PROFIT, LOSS, BREAKEVEN)

    Color coding suggestions for frontend:
    - PROFIT days: Green
    - LOSS days: Red
    - BREAKEVEN days: Gray/Yellow
    - No trades: No highlight
    """
    try:
        result = await analytics_service.get_calendar(
            user_id=current_user.id,
            year=year,
            month=month,
        )
        logger.info(
            "Calendar data retrieved",
            user_id=current_user.id,
            year=year,
            month=month,
            trades_count=result.monthly_trades,
        )
        return result

    except Exception as e:
        logger.error(
            "Failed to get calendar data",
            error=str(e),
            user_id=current_user.id,
            year=year,
            month=month,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve calendar data",
        )


@router.get(
    "/current",
    response_model=CalendarResponse,
    summary="Get current month calendar",
    description="Get trades for the current month in calendar format.",
)
async def get_current_month_calendar(
    current_user: ActiveUser,
    analytics_service: AnalyticsServiceDep,
) -> CalendarResponse:
    """
    Get calendar for the current month.

    Convenience endpoint that automatically uses the current year and month.
    Returns the same data structure as /calendar/trades.
    """
    now = datetime.utcnow()
    return await analytics_service.get_calendar(
        user_id=current_user.id,
        year=now.year,
        month=now.month,
    )


@router.get(
    "/range",
    response_model=list[CalendarResponse],
    summary="Get calendar range",
    description="Get trades for a range of months.",
)
async def get_calendar_range(
    current_user: ActiveUser,
    analytics_service: AnalyticsServiceDep,
    start_year: int = Query(..., ge=2000, le=2100, description="Start year"),
    start_month: int = Query(..., ge=1, le=12, description="Start month"),
    end_year: int = Query(..., ge=2000, le=2100, description="End year"),
    end_month: int = Query(..., ge=1, le=12, description="End month"),
) -> list[CalendarResponse]:
    """
    Get calendar data for a range of months.

    Useful for multi-month calendar views or yearly overviews.

    Parameters:
    - **start_year/start_month**: Start of range
    - **end_year/end_month**: End of range (inclusive)

    Returns a list of CalendarResponse objects, one per month.
    Maximum range is 12 months to prevent excessive data loading.
    """
    # Validate range
    start_date = datetime(start_year, start_month, 1)
    end_date = datetime(end_year, end_month, 1)

    if end_date < start_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="End date must be after start date",
        )

    # Calculate months in range
    months_diff = (end_year - start_year) * 12 + (end_month - start_month)
    if months_diff > 12:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum range is 12 months",
        )

    # Fetch each month
    results = []
    current_year = start_year
    current_month = start_month

    while (current_year, current_month) <= (end_year, end_month):
        calendar_data = await analytics_service.get_calendar(
            user_id=current_user.id,
            year=current_year,
            month=current_month,
        )
        results.append(calendar_data)

        # Move to next month
        if current_month == 12:
            current_month = 1
            current_year += 1
        else:
            current_month += 1

    logger.info(
        "Calendar range retrieved",
        user_id=current_user.id,
        months=len(results),
    )

    return results
