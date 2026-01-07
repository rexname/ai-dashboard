"""
AI service for generating trading insights and reports.

Provides async integration with OpenAI API for generating trade insights
and performance reports. Falls back to mock responses when AI service
is disabled or unavailable.
"""

import asyncio
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.core.exceptions import AIServiceDisabledError, AIServiceError
from app.core.logging import get_logger
from app.models.trade import Trade, TradeStatus
from app.schemas.ai import (
    AIInsightRequest,
    AIInsightResponse,
    AIReportRequest,
    AIReportResponse,
    PerformanceMetrics,
    PsychologyInsight,
    ReportType,
    TradingPattern,
)

logger = get_logger(__name__)


class AIService:
    """
    Service for AI-powered trading insights.

    Provides methods for generating trade insights and performance reports
    using OpenAI's API. Implements async operations with retry logic and
    graceful fallback to mock responses.

    Tradeoffs:
    - Uses httpx instead of openai SDK for more control over async behavior
    - Implements retry with exponential backoff for resilience
    - Mock mode allows testing without API key
    - Non-blocking design suitable for FastAPI's async nature
    """

    OPENAI_API_URL = "https://api.openai.com/v1/chat/completions"

    def __init__(self) -> None:
        """Initialize AI service."""
        self.enabled = settings.AI_SERVICE_ENABLED
        self.api_key = settings.OPENAI_API_KEY
        self.model = settings.OPENAI_MODEL
        self.timeout = settings.AI_REQUEST_TIMEOUT
        self._last_request_at: datetime | None = None

    @property
    def is_configured(self) -> bool:
        """Check if API key is configured."""
        return bool(self.api_key and self.api_key.startswith("sk-"))

    async def generate_trade_insight(
        self,
        trade: Trade,
        request: AIInsightRequest,
    ) -> AIInsightResponse:
        """
        Generate AI insight for a specific trade.

        Args:
            trade: The trade to analyze.
            request: Insight request options.

        Returns:
            AIInsightResponse with generated insight.

        Raises:
            AIServiceDisabledError: If AI service is disabled.
            AIServiceError: If API call fails.
        """
        if not self.enabled:
            logger.info("AI service disabled, returning mock insight")
            return self._generate_mock_insight(trade)

        if not self.is_configured:
            logger.warning("AI service enabled but API key not configured")
            return self._generate_mock_insight(trade)

        try:
            prompt = self._build_trade_insight_prompt(trade, request)
            response = await self._call_openai(prompt)
            insight = self._parse_insight_response(trade.id, response)
            self._last_request_at = datetime.utcnow()
            return insight

        except Exception as e:
            logger.error("AI insight generation failed", error=str(e), trade_id=trade.id)
            # Fallback to mock on error
            return self._generate_mock_insight(trade)

    async def generate_report(
        self,
        trades: list[Trade],
        request: AIReportRequest,
        user_id: int,
    ) -> AIReportResponse:
        """
        Generate AI-powered trading report.

        Args:
            trades: List of trades to analyze.
            request: Report request options.
            user_id: The user's ID.

        Returns:
            AIReportResponse with generated report.

        Raises:
            AIServiceDisabledError: If AI service is disabled.
            AIServiceError: If API call fails.
        """
        # Determine date range
        if request.report_type == ReportType.WEEKLY:
            date_from = datetime.utcnow() - timedelta(days=7)
            date_to = datetime.utcnow()
        elif request.report_type == ReportType.MONTHLY:
            date_from = datetime.utcnow() - timedelta(days=30)
            date_to = datetime.utcnow()
        else:
            date_from = request.date_from or datetime.utcnow() - timedelta(days=30)
            date_to = request.date_to or datetime.utcnow()

        # Filter trades by date range
        filtered_trades = [t for t in trades if t.date_open >= date_from and t.date_open <= date_to]

        # Calculate performance metrics
        metrics = self._calculate_performance_metrics(filtered_trades)

        if not self.enabled or not self.is_configured:
            logger.info("AI service disabled, returning mock report")
            return self._generate_mock_report(filtered_trades, request, date_from, date_to, metrics)

        try:
            prompt = self._build_report_prompt(filtered_trades, request, metrics)
            response = await self._call_openai(prompt)
            report = self._parse_report_response(
                response, request, date_from, date_to, metrics, len(filtered_trades)
            )
            self._last_request_at = datetime.utcnow()
            return report

        except Exception as e:
            logger.error("AI report generation failed", error=str(e))
            return self._generate_mock_report(filtered_trades, request, date_from, date_to, metrics)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type(httpx.HTTPError),
    )
    async def _call_openai(self, prompt: str) -> str:
        """
        Make async API call to OpenAI.

        Args:
            prompt: The prompt to send.

        Returns:
            Response content string.

        Raises:
            AIServiceError: If API call fails.
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are an expert trading analyst and psychologist. "
                        "Analyze trading data and provide actionable insights. "
                        "Be specific, data-driven, and focus on improvement areas. "
                        "Keep responses structured and concise."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.7,
            "max_tokens": 1500,
        }

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    self.OPENAI_API_URL,
                    headers=headers,
                    json=payload,
                    timeout=self.timeout,
                )
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"]

            except httpx.HTTPStatusError as e:
                logger.error(
                    "OpenAI API error",
                    status_code=e.response.status_code,
                    detail=e.response.text,
                )
                raise AIServiceError(
                    message=f"OpenAI API returned {e.response.status_code}",
                    details={"status_code": e.response.status_code},
                )
            except httpx.TimeoutException:
                logger.error("OpenAI API timeout")
                raise AIServiceError(message="OpenAI API request timed out")
            except Exception as e:
                logger.error("OpenAI API unexpected error", error=str(e))
                raise AIServiceError(message=str(e))

    def _build_trade_insight_prompt(
        self,
        trade: Trade,
        request: AIInsightRequest,
    ) -> str:
        """Build prompt for trade insight generation."""
        # Format trade data
        trade_info = f"""
Trade Analysis Request:
- Symbol: {trade.symbol}
- Market: {trade.market.value}
- Direction: {trade.direction.value}
- Status: {trade.status.value}
- Entry Price: {trade.entry_price}
- Exit Price: {trade.exit_price or "N/A (still open)"}
- Size: {trade.size}
- Leverage: {trade.leverage or 1}x
- PnL: {trade.pnl or "N/A"}
- PnL %: {trade.pnl_percent or "N/A"}
- Risk/Reward: {trade.risk_reward_ratio or "N/A"}
- Stop Loss: {trade.stop_loss or "Not set"}
- Take Profit: {trade.take_profit or "Not set"}
- Strategy: {trade.strategy_tag or "Not specified"}
- Setup Type: {trade.setup_type or "Not specified"}
- Timeframe: {trade.timeframe or "Not specified"}
- Emotion Tag: {trade.emotion_tag or "Not specified"}
- Notes: {trade.notes or "No notes"}
"""

        sections = ["Analyze this trade and provide:"]

        if request.include_market_context:
            sections.append("1. Market context and timing analysis")

        if request.include_psychology:
            sections.append("2. Psychological aspects and emotional discipline assessment")

        if request.include_improvement:
            sections.append("3. Specific improvement suggestions for future trades")

        sections.append("4. Key observations and overall assessment")
        sections.append("5. Rate the trade execution (1-10) with justification")

        return trade_info + "\n" + "\n".join(sections)

    def _build_report_prompt(
        self,
        trades: list[Trade],
        request: AIReportRequest,
        metrics: PerformanceMetrics,
    ) -> str:
        """Build prompt for report generation."""
        # Summarize trades
        symbols = {}
        strategies = {}
        directions = {"LONG": 0, "SHORT": 0}
        emotions = {}

        for trade in trades:
            symbols[trade.symbol] = symbols.get(trade.symbol, 0) + 1
            if trade.strategy_tag:
                strategies[trade.strategy_tag] = strategies.get(trade.strategy_tag, 0) + 1
            directions[trade.direction.value] += 1
            if trade.emotion_tag:
                emotions[trade.emotion_tag] = emotions.get(trade.emotion_tag, 0) + 1

        prompt = f"""
Trading Performance Report Request ({request.report_type.value}):

Performance Metrics:
- Total Trades: {metrics.total_trades}
- Winning Trades: {metrics.winning_trades}
- Losing Trades: {metrics.losing_trades}
- Win Rate: {metrics.win_rate}%
- Total PnL: {metrics.total_pnl}
- Average PnL: {metrics.average_pnl}
- Best Trade: {metrics.best_trade_pnl}
- Worst Trade: {metrics.worst_trade_pnl}
- Average Winner: {metrics.average_winner}
- Average Loser: {metrics.average_loser}
- Profit Factor: {metrics.profit_factor or "N/A"}
- Max Consecutive Wins: {metrics.max_consecutive_wins}
- Max Consecutive Losses: {metrics.max_consecutive_losses}

Symbol Distribution: {dict(sorted(symbols.items(), key=lambda x: -x[1])[:5])}
Strategy Distribution: {dict(sorted(strategies.items(), key=lambda x: -x[1])[:5])}
Direction Split: {directions}
Emotion Tags: {dict(sorted(emotions.items(), key=lambda x: -x[1])[:5]) if emotions else "Not tracked"}

Generate a comprehensive trading report including:
"""

        sections = []
        sections.append("1. Executive summary (2-3 sentences)")

        if request.include_patterns:
            sections.append("2. Identified trading patterns (positive and negative)")

        if request.include_psychology:
            sections.append("3. Psychological analysis and emotional patterns")

        if request.include_recommendations:
            sections.append("4. Top 3-5 actionable recommendations")
            sections.append("5. Suggested goals for next period")

        sections.append("6. Key strengths to maintain")
        sections.append("7. Primary areas for improvement")

        return prompt + "\n".join(sections)

    def _parse_insight_response(
        self,
        trade_id: int,
        response: str,
    ) -> AIInsightResponse:
        """Parse OpenAI response into AIInsightResponse."""
        # Simple parsing - in production would use structured output or better parsing
        lines = response.strip().split("\n")

        # Extract sections heuristically
        observations = []
        strengths = []
        weaknesses = []
        suggestions = []

        current_section = None

        for line in lines:
            line = line.strip()
            if not line:
                continue

            lower_line = line.lower()
            if "observation" in lower_line or "key point" in lower_line:
                current_section = observations
            elif "strength" in lower_line or "positive" in lower_line:
                current_section = strengths
            elif "weakness" in lower_line or "improve" in lower_line or "area" in lower_line:
                current_section = weaknesses
            elif "suggestion" in lower_line or "recommend" in lower_line:
                current_section = suggestions
            elif current_section is not None and line.startswith(("-", "*", "•", "1", "2", "3")):
                # Clean up bullet point
                clean_line = line.lstrip("-*•0123456789.). ")
                if clean_line:
                    current_section.append(clean_line)

        # Determine sentiment
        sentiment = "neutral"
        if strengths and len(strengths) > len(weaknesses):
            sentiment = "positive"
        elif weaknesses and len(weaknesses) > len(strengths):
            sentiment = "negative"

        return AIInsightResponse(
            trade_id=trade_id,
            insight=response,
            key_observations=observations[:5],
            strengths=strengths[:5],
            weaknesses=weaknesses[:5],
            suggestions=suggestions[:5],
            sentiment=sentiment,
            confidence_score=0.8,
            generated_at=datetime.utcnow(),
            is_mock=False,
        )

    def _parse_report_response(
        self,
        response: str,
        request: AIReportRequest,
        date_from: datetime,
        date_to: datetime,
        metrics: PerformanceMetrics,
        trades_count: int,
    ) -> AIReportResponse:
        """Parse OpenAI response into AIReportResponse."""
        # Extract executive summary (first paragraph)
        paragraphs = response.split("\n\n")
        executive_summary = paragraphs[0] if paragraphs else response[:500]

        # Simple extraction of lists
        recommendations = []
        strengths = []
        improvements = []
        goals = []

        for line in response.split("\n"):
            line = line.strip()
            if not line:
                continue

            if line.startswith(("-", "*", "•")):
                clean_line = line.lstrip("-*• ")
                lower_response = response.lower()

                # Determine which list based on context
                line_pos = response.find(line)
                context_before = response[max(0, line_pos - 200) : line_pos].lower()

                if "recommend" in context_before or "suggest" in context_before:
                    recommendations.append(clean_line)
                elif "strength" in context_before:
                    strengths.append(clean_line)
                elif "improve" in context_before or "weakness" in context_before:
                    improvements.append(clean_line)
                elif "goal" in context_before:
                    goals.append(clean_line)

        return AIReportResponse(
            report_type=request.report_type,
            date_from=date_from,
            date_to=date_to,
            generated_at=datetime.utcnow(),
            executive_summary=executive_summary,
            performance_metrics=metrics,
            patterns_identified=[],  # Would need more sophisticated parsing
            psychology_insights=[],
            key_strengths=strengths[:5] or ["Consistent trading activity"],
            areas_for_improvement=improvements[:5] or ["Continue refining strategy"],
            recommendations=recommendations[:5] or ["Review losing trades for patterns"],
            suggested_goals=goals[:3] or ["Maintain discipline", "Track emotions"],
            trades_analyzed=trades_count,
            is_mock=False,
        )

    def _generate_mock_insight(self, trade: Trade) -> AIInsightResponse:
        """Generate mock insight when AI is disabled."""
        is_winner = trade.pnl is not None and trade.pnl > 0
        is_closed = trade.status == TradeStatus.CLOSED

        observations = [
            f"Trade on {trade.symbol} with {trade.direction.value} direction",
            f"Position size: {trade.size} with {trade.leverage or 1}x leverage",
        ]

        if trade.risk_reward_ratio:
            observations.append(f"Risk/Reward ratio: {trade.risk_reward_ratio}")

        strengths = []
        weaknesses = []
        suggestions = []

        if trade.stop_loss:
            strengths.append("Stop loss was set - good risk management")
        else:
            weaknesses.append("No stop loss set - consider always using stops")
            suggestions.append("Set stop loss on every trade to limit downside risk")

        if trade.take_profit:
            strengths.append("Take profit target defined")
        else:
            suggestions.append("Define take profit levels before entering trades")

        if trade.notes:
            strengths.append("Trade notes documented - good journaling habit")
        else:
            suggestions.append("Add detailed notes to improve future analysis")

        if is_closed and is_winner:
            insight = (
                f"Profitable {trade.direction.value} trade on {trade.symbol}. "
                f"The trade closed with a PnL of {trade.pnl} ({trade.pnl_percent}%). "
                "Review what worked well and document it for future reference."
            )
            strengths.append("Trade executed profitably")
        elif is_closed:
            insight = (
                f"This {trade.direction.value} trade on {trade.symbol} resulted in a loss. "
                f"PnL: {trade.pnl} ({trade.pnl_percent}%). "
                "Analyze entry timing and market conditions to improve future setups."
            )
            suggestions.append("Review entry timing and market conditions")
        else:
            insight = (
                f"Open {trade.direction.value} position on {trade.symbol}. "
                f"Current entry at {trade.entry_price}. "
                "Monitor position and stick to your trading plan."
            )
            suggestions.append("Monitor position and maintain discipline")

        return AIInsightResponse(
            trade_id=trade.id,
            insight=insight,
            key_observations=observations,
            strengths=strengths,
            weaknesses=weaknesses,
            suggestions=suggestions,
            sentiment="positive" if is_winner else ("negative" if is_closed else "neutral"),
            confidence_score=0.5,  # Lower confidence for mock
            generated_at=datetime.utcnow(),
            is_mock=True,
        )

    def _generate_mock_report(
        self,
        trades: list[Trade],
        request: AIReportRequest,
        date_from: datetime,
        date_to: datetime,
        metrics: PerformanceMetrics,
    ) -> AIReportResponse:
        """Generate mock report when AI is disabled."""
        # Generate executive summary
        if metrics.total_trades == 0:
            summary = "No trades recorded in this period. Consider starting with paper trading to build experience."
        elif metrics.win_rate >= 50:
            summary = (
                f"Positive trading period with {metrics.total_trades} trades and "
                f"{metrics.win_rate}% win rate. Total PnL: {metrics.total_pnl}. "
                "Focus on maintaining consistency and improving risk management."
            )
        else:
            summary = (
                f"Challenging period with {metrics.total_trades} trades. "
                f"Win rate at {metrics.win_rate}% indicates room for improvement. "
                "Review losing trades for common patterns and adjust strategy."
            )

        # Generate patterns
        patterns = []
        if metrics.max_consecutive_losses >= 3:
            patterns.append(
                TradingPattern(
                    pattern_name="Loss Streaks",
                    description=f"Experienced {metrics.max_consecutive_losses} consecutive losses",
                    frequency=1,
                    impact="negative",
                    examples=[],
                )
            )

        # Psychology insights
        psychology = []
        emotions_found = [t.emotion_tag for t in trades if t.emotion_tag]
        if emotions_found:
            fear_count = sum(1 for e in emotions_found if "fear" in e.lower())
            greed_count = sum(1 for e in emotions_found if "greed" in e.lower())

            if fear_count > len(emotions_found) * 0.3:
                psychology.append(
                    PsychologyInsight(
                        category="Fear Management",
                        observation="High frequency of fear-related emotions detected",
                        severity="medium",
                        recommendation="Work on building confidence through smaller position sizes",
                    )
                )

            if greed_count > len(emotions_found) * 0.3:
                psychology.append(
                    PsychologyInsight(
                        category="Greed Control",
                        observation="Greed-related emotions affecting decisions",
                        severity="high",
                        recommendation="Implement strict take-profit rules",
                    )
                )

        # Strengths and improvements
        strengths = []
        improvements = []

        if metrics.win_rate >= 50:
            strengths.append("Above 50% win rate demonstrates edge")
        else:
            improvements.append("Work on improving trade selection criteria")

        if metrics.profit_factor and metrics.profit_factor > Decimal("1.5"):
            strengths.append("Strong profit factor indicates good risk management")
        elif metrics.profit_factor:
            improvements.append("Improve profit factor by cutting losses faster")

        trades_with_notes = sum(1 for t in trades if t.notes)
        if trades_with_notes >= len(trades) * 0.8:
            strengths.append("Excellent trade journaling habits")
        else:
            improvements.append("Document more trades with detailed notes")

        # Recommendations
        recommendations = [
            "Review all losing trades for common entry mistakes",
            "Ensure stop losses are set on every trade",
            "Track emotional state before and after trades",
        ]

        if metrics.average_loser and metrics.average_winner:
            if abs(metrics.average_loser) > metrics.average_winner:
                recommendations.insert(0, "Improve risk/reward by cutting losses faster")

        # Goals
        goals = [
            f"Achieve {min(metrics.win_rate + Decimal('5'), Decimal('65'))}% win rate",
            "Document emotional state for every trade",
            "Review and optimize one trading strategy",
        ]

        return AIReportResponse(
            report_type=request.report_type,
            date_from=date_from,
            date_to=date_to,
            generated_at=datetime.utcnow(),
            executive_summary=summary,
            performance_metrics=metrics,
            patterns_identified=patterns,
            psychology_insights=psychology,
            key_strengths=strengths or ["Active trading engagement"],
            areas_for_improvement=improvements or ["Continue learning and adapting"],
            recommendations=recommendations,
            suggested_goals=goals,
            trades_analyzed=len(trades),
            is_mock=True,
        )

    def _calculate_performance_metrics(self, trades: list[Trade]) -> PerformanceMetrics:
        """Calculate performance metrics from trades."""
        if not trades:
            return PerformanceMetrics()

        closed_trades = [t for t in trades if t.status == TradeStatus.CLOSED]
        winning_trades = [t for t in closed_trades if t.pnl and t.pnl > 0]
        losing_trades = [t for t in closed_trades if t.pnl and t.pnl < 0]

        total_pnl = sum(t.pnl or Decimal("0") for t in closed_trades)
        winning_pnl = sum(t.pnl or Decimal("0") for t in winning_trades)
        losing_pnl = sum(abs(t.pnl or Decimal("0")) for t in losing_trades)

        win_rate = Decimal("0")
        if closed_trades:
            win_rate = Decimal(len(winning_trades)) / Decimal(len(closed_trades)) * 100

        avg_winner = Decimal("0")
        if winning_trades:
            avg_winner = winning_pnl / len(winning_trades)

        avg_loser = Decimal("0")
        if losing_trades:
            avg_loser = -losing_pnl / len(losing_trades)

        profit_factor = None
        if losing_pnl > 0:
            profit_factor = winning_pnl / losing_pnl

        # Calculate streaks
        max_wins = 0
        max_losses = 0
        current_wins = 0
        current_losses = 0

        for trade in sorted(closed_trades, key=lambda t: t.date_close or t.date_open):
            if trade.pnl and trade.pnl > 0:
                current_wins += 1
                current_losses = 0
                max_wins = max(max_wins, current_wins)
            elif trade.pnl and trade.pnl < 0:
                current_losses += 1
                current_wins = 0
                max_losses = max(max_losses, current_losses)

        # Find best/worst symbols and strategies
        symbol_pnl: dict[str, Decimal] = {}
        strategy_pnl: dict[str, Decimal] = {}

        for trade in closed_trades:
            pnl = trade.pnl or Decimal("0")
            symbol_pnl[trade.symbol] = symbol_pnl.get(trade.symbol, Decimal("0")) + pnl
            if trade.strategy_tag:
                strategy_pnl[trade.strategy_tag] = (
                    strategy_pnl.get(trade.strategy_tag, Decimal("0")) + pnl
                )

        best_symbol = max(symbol_pnl, key=lambda k: symbol_pnl[k]) if symbol_pnl else None
        worst_symbol = min(symbol_pnl, key=lambda k: symbol_pnl[k]) if symbol_pnl else None
        best_strategy = max(strategy_pnl, key=lambda k: strategy_pnl[k]) if strategy_pnl else None
        worst_strategy = min(strategy_pnl, key=lambda k: strategy_pnl[k]) if strategy_pnl else None

        # Most traded symbol
        symbol_counts = {}
        for trade in trades:
            symbol_counts[trade.symbol] = symbol_counts.get(trade.symbol, 0) + 1
        most_traded = max(symbol_counts, key=lambda k: symbol_counts[k]) if symbol_counts else None

        return PerformanceMetrics(
            total_trades=len(trades),
            winning_trades=len(winning_trades),
            losing_trades=len(losing_trades),
            win_rate=win_rate,
            total_pnl=total_pnl,
            average_pnl=total_pnl / len(closed_trades) if closed_trades else Decimal("0"),
            best_trade_pnl=max((t.pnl for t in closed_trades if t.pnl), default=Decimal("0")),
            worst_trade_pnl=min((t.pnl for t in closed_trades if t.pnl), default=Decimal("0")),
            average_winner=avg_winner,
            average_loser=avg_loser,
            profit_factor=profit_factor,
            max_consecutive_wins=max_wins,
            max_consecutive_losses=max_losses,
            most_traded_symbol=most_traded,
            best_performing_symbol=best_symbol,
            worst_performing_symbol=worst_symbol,
            best_strategy=best_strategy,
            worst_strategy=worst_strategy,
        )

    async def health_check(self) -> dict[str, Any]:
        """
        Check AI service health status.

        Returns:
            Health status dictionary.
        """
        return {
            "service_enabled": self.enabled,
            "api_key_configured": self.is_configured,
            "model": self.model,
            "status": "healthy" if self.enabled and self.is_configured else "degraded",
            "last_request_at": self._last_request_at,
        }
