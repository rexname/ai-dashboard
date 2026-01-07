"""
Pydantic schemas for AI service operations.

Defines request/response models for AI-powered insights and reports.
"""

from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, Field


class ReportType(str, Enum):
    """Report type enumeration."""

    WEEKLY = "weekly"
    MONTHLY = "monthly"
    CUSTOM = "custom"


class AIInsightRequest(BaseModel):
    """Schema for requesting AI insight on a single trade."""

    include_market_context: bool = Field(
        default=True,
        description="Include market context in the analysis",
    )
    include_psychology: bool = Field(
        default=True,
        description="Include psychological analysis",
    )
    include_improvement: bool = Field(
        default=True,
        description="Include improvement suggestions",
    )


class AIInsightResponse(BaseModel):
    """Schema for AI insight response."""

    trade_id: int
    insight: str = Field(description="AI-generated insight text")
    key_observations: list[str] = Field(
        default_factory=list,
        description="Key observations from the trade",
    )
    strengths: list[str] = Field(
        default_factory=list,
        description="Identified strengths in the trade",
    )
    weaknesses: list[str] = Field(
        default_factory=list,
        description="Identified weaknesses or areas for improvement",
    )
    suggestions: list[str] = Field(
        default_factory=list,
        description="Actionable suggestions for improvement",
    )
    sentiment: str | None = Field(
        default=None,
        description="Overall sentiment (positive, negative, neutral)",
    )
    confidence_score: float | None = Field(
        default=None,
        ge=0,
        le=1,
        description="Confidence score of the analysis (0-1)",
    )
    generated_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Timestamp when insight was generated",
    )
    is_mock: bool = Field(
        default=False,
        description="Whether this is a mock response (AI service disabled)",
    )


class AIReportRequest(BaseModel):
    """Schema for requesting AI-generated trading report."""

    report_type: ReportType = Field(
        default=ReportType.WEEKLY,
        description="Type of report to generate",
    )
    date_from: datetime | None = Field(
        default=None,
        description="Start date for custom reports",
    )
    date_to: datetime | None = Field(
        default=None,
        description="End date for custom reports",
    )
    include_patterns: bool = Field(
        default=True,
        description="Include pattern analysis",
    )
    include_psychology: bool = Field(
        default=True,
        description="Include psychological analysis",
    )
    include_recommendations: bool = Field(
        default=True,
        description="Include improvement recommendations",
    )


class TradingPattern(BaseModel):
    """Schema for identified trading pattern."""

    pattern_name: str
    description: str
    frequency: int = Field(description="How often this pattern occurs")
    impact: str = Field(description="positive, negative, or neutral")
    examples: list[int] = Field(
        default_factory=list,
        description="Trade IDs that demonstrate this pattern",
    )


class PsychologyInsight(BaseModel):
    """Schema for psychological insight."""

    category: str = Field(description="Category of psychological insight")
    observation: str
    severity: str = Field(
        default="medium",
        description="low, medium, or high",
    )
    recommendation: str | None = None


class PerformanceMetrics(BaseModel):
    """Schema for performance metrics in report."""

    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    win_rate: Decimal = Decimal("0.0")
    total_pnl: Decimal = Decimal("0.0")
    average_pnl: Decimal = Decimal("0.0")
    best_trade_pnl: Decimal = Decimal("0.0")
    worst_trade_pnl: Decimal = Decimal("0.0")
    average_winner: Decimal = Decimal("0.0")
    average_loser: Decimal = Decimal("0.0")
    profit_factor: Decimal | None = None
    max_consecutive_wins: int = 0
    max_consecutive_losses: int = 0
    most_traded_symbol: str | None = None
    best_performing_symbol: str | None = None
    worst_performing_symbol: str | None = None
    best_strategy: str | None = None
    worst_strategy: str | None = None


class AIReportResponse(BaseModel):
    """Schema for AI-generated trading report response."""

    report_type: ReportType
    date_from: datetime
    date_to: datetime
    generated_at: datetime = Field(default_factory=datetime.utcnow)

    # Summary
    executive_summary: str = Field(
        description="High-level summary of trading performance",
    )

    # Performance
    performance_metrics: PerformanceMetrics

    # Patterns
    patterns_identified: list[TradingPattern] = Field(
        default_factory=list,
        description="Identified trading patterns",
    )

    # Psychology
    psychology_insights: list[PsychologyInsight] = Field(
        default_factory=list,
        description="Psychological observations",
    )

    # Strengths and weaknesses
    key_strengths: list[str] = Field(
        default_factory=list,
        description="Key strengths identified",
    )
    areas_for_improvement: list[str] = Field(
        default_factory=list,
        description="Areas needing improvement",
    )

    # Recommendations
    recommendations: list[str] = Field(
        default_factory=list,
        description="Actionable recommendations",
    )

    # Goals
    suggested_goals: list[str] = Field(
        default_factory=list,
        description="Suggested goals for next period",
    )

    # Metadata
    trades_analyzed: int = Field(
        description="Number of trades analyzed",
    )
    is_mock: bool = Field(
        default=False,
        description="Whether this is a mock response",
    )


class AIHealthResponse(BaseModel):
    """Schema for AI service health check response."""

    service_enabled: bool
    api_key_configured: bool
    model: str
    status: str = Field(description="healthy, degraded, or unavailable")
    last_request_at: datetime | None = None
    error_message: str | None = None
