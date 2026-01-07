"""
AI Insights API routes.

Provides endpoints for AI-powered trade analysis and report generation.
Uses the AIService which integrates with OpenAI or falls back to mock responses.
"""

from datetime import datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, status

from app.api.deps import (
    ActiveUser,
    AIServiceDep,
    AsyncSessionDep,
    TradeServiceDep,
)
from app.core.exceptions import AIServiceDisabledError, AIServiceError, NotFoundError
from app.core.logging import get_logger
from app.repositories.trade_repository import TradeRepository
from app.schemas.ai import (
    AIHealthResponse,
    AIInsightRequest,
    AIInsightResponse,
    AIReportRequest,
    AIReportResponse,
    ReportType,
)

logger = get_logger(__name__)

router = APIRouter()


@router.post(
    "/insight/{trade_id}",
    response_model=AIInsightResponse,
    summary="Generate trade insight",
    description="Generate AI-powered insight for a specific trade.",
)
async def generate_trade_insight(
    trade_id: int,
    request: AIInsightRequest,
    current_user: ActiveUser,
    ai_service: AIServiceDep,
    trade_service: TradeServiceDep,
    session: AsyncSessionDep,
    background_tasks: BackgroundTasks,
) -> AIInsightResponse:
    """
    Generate AI insight for a trade.

    Analyzes the trade and generates insights including:
    - Key observations about the trade
    - Strengths identified
    - Weaknesses and areas for improvement
    - Actionable suggestions
    - Overall sentiment assessment

    Options:
    - **include_market_context**: Include market context in analysis
    - **include_psychology**: Include psychological analysis
    - **include_improvement**: Include improvement suggestions

    If AI service is disabled or unavailable, returns a mock insight.
    The insight is also saved to the trade's ai_insight field.
    """
    # Get the trade
    try:
        trade_response = await trade_service.get_trade(
            trade_id=trade_id,
            user_id=current_user.id,
        )
    except NotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=e.message,
        )

    # Get the actual trade model for AI analysis
    trade_repo = TradeRepository(session)
    trade = await trade_repo.get_trade_for_user(trade_id, current_user.id)

    if trade is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Trade with ID {trade_id} not found",
        )

    try:
        # Generate insight
        insight = await ai_service.generate_trade_insight(trade, request)

        # Save insight to trade in background
        async def save_insight():
            await trade_service.update_ai_insight(
                trade_id=trade_id,
                user_id=current_user.id,
                insight=insight.insight,
            )

        background_tasks.add_task(save_insight)

        logger.info(
            "AI insight generated",
            trade_id=trade_id,
            user_id=current_user.id,
            is_mock=insight.is_mock,
        )

        return insight

    except AIServiceError as e:
        logger.error(
            "AI insight generation failed",
            error=str(e),
            trade_id=trade_id,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=e.message,
        )


@router.post(
    "/report",
    response_model=AIReportResponse,
    summary="Generate trading report",
    description="Generate AI-powered trading performance report.",
)
async def generate_report(
    request: AIReportRequest,
    current_user: ActiveUser,
    ai_service: AIServiceDep,
    session: AsyncSessionDep,
) -> AIReportResponse:
    """
    Generate AI trading report.

    Analyzes trading history and generates a comprehensive report including:
    - Executive summary
    - Performance metrics
    - Identified trading patterns
    - Psychological insights
    - Key strengths and areas for improvement
    - Actionable recommendations
    - Suggested goals for next period

    Report types:
    - **weekly**: Last 7 days
    - **monthly**: Last 30 days
    - **custom**: Custom date range (requires date_from and date_to)

    Options:
    - **include_patterns**: Include pattern analysis
    - **include_psychology**: Include psychological analysis
    - **include_recommendations**: Include improvement recommendations

    If AI service is disabled, returns a mock report with basic analysis.
    """
    # Determine date range
    if request.report_type == ReportType.WEEKLY:
        date_from = datetime.utcnow() - timedelta(days=7)
        date_to = datetime.utcnow()
    elif request.report_type == ReportType.MONTHLY:
        date_from = datetime.utcnow() - timedelta(days=30)
        date_to = datetime.utcnow()
    else:
        if request.date_from is None or request.date_to is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Custom report type requires date_from and date_to",
            )
        date_from = request.date_from
        date_to = request.date_to

    # Get trades for the period
    trade_repo = TradeRepository(session)
    trades = await trade_repo.get_trades_by_date_range(
        user_id=current_user.id,
        date_from=date_from,
        date_to=date_to,
    )

    if not trades:
        logger.info(
            "No trades found for report",
            user_id=current_user.id,
            date_from=date_from,
            date_to=date_to,
        )
        # Return empty report
        from app.schemas.ai import PerformanceMetrics

        return AIReportResponse(
            report_type=request.report_type,
            date_from=date_from,
            date_to=date_to,
            generated_at=datetime.utcnow(),
            executive_summary="No trades recorded in this period. Start trading to generate insights.",
            performance_metrics=PerformanceMetrics(),
            patterns_identified=[],
            psychology_insights=[],
            key_strengths=[],
            areas_for_improvement=["Begin recording trades to track performance"],
            recommendations=["Start with a paper trading journal to build habits"],
            suggested_goals=["Record at least 10 trades this period"],
            trades_analyzed=0,
            is_mock=True,
        )

    try:
        # Generate report
        report = await ai_service.generate_report(
            trades=trades,
            request=request,
            user_id=current_user.id,
        )

        logger.info(
            "AI report generated",
            user_id=current_user.id,
            report_type=request.report_type.value,
            trades_analyzed=len(trades),
            is_mock=report.is_mock,
        )

        return report

    except AIServiceError as e:
        logger.error(
            "AI report generation failed",
            error=str(e),
            user_id=current_user.id,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=e.message,
        )


@router.get(
    "/health",
    response_model=AIHealthResponse,
    summary="AI service health",
    description="Check AI service health and configuration status.",
)
async def check_ai_health(
    ai_service: AIServiceDep,
) -> AIHealthResponse:
    """
    Check AI service health.

    Returns:
    - **service_enabled**: Whether AI service is enabled in config
    - **api_key_configured**: Whether API key is set
    - **model**: Configured AI model
    - **status**: healthy, degraded, or unavailable
    - **last_request_at**: Timestamp of last successful request
    """
    health = await ai_service.health_check()

    return AIHealthResponse(
        service_enabled=health["service_enabled"],
        api_key_configured=health["api_key_configured"],
        model=health["model"],
        status=health["status"],
        last_request_at=health["last_request_at"],
    )


@router.post(
    "/insight/{trade_id}/regenerate",
    response_model=AIInsightResponse,
    summary="Regenerate trade insight",
    description="Force regenerate AI insight for a trade, replacing existing insight.",
)
async def regenerate_trade_insight(
    trade_id: int,
    current_user: ActiveUser,
    ai_service: AIServiceDep,
    trade_service: TradeServiceDep,
    session: AsyncSessionDep,
) -> AIInsightResponse:
    """
    Regenerate AI insight for a trade.

    Forces a new AI analysis even if one already exists.
    Useful when:
    - Trade has been updated with new information
    - User wants a fresh perspective
    - Previous insight was a mock and AI is now available

    The new insight replaces the existing one.
    """
    # Get the trade
    trade_repo = TradeRepository(session)
    trade = await trade_repo.get_trade_for_user(trade_id, current_user.id)

    if trade is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Trade with ID {trade_id} not found",
        )

    try:
        # Generate new insight with all options enabled
        request = AIInsightRequest(
            include_market_context=True,
            include_psychology=True,
            include_improvement=True,
        )
        insight = await ai_service.generate_trade_insight(trade, request)

        # Save new insight
        await trade_service.update_ai_insight(
            trade_id=trade_id,
            user_id=current_user.id,
            insight=insight.insight,
        )

        logger.info(
            "AI insight regenerated",
            trade_id=trade_id,
            user_id=current_user.id,
            is_mock=insight.is_mock,
        )

        return insight

    except AIServiceError as e:
        logger.error(
            "AI insight regeneration failed",
            error=str(e),
            trade_id=trade_id,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=e.message,
        )
