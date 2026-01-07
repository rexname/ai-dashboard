"""
Pydantic schemas for request/response validation.

Exports all schema classes used for API input/output serialization.
"""

from app.schemas.ai import (
    AIInsightRequest,
    AIInsightResponse,
    AIReportRequest,
    AIReportResponse,
)
from app.schemas.analytics import (
    AnalyticsSummary,
    CalendarDay,
    CalendarResponse,
    PnLDataPoint,
    SymbolDistribution,
    WinRateDataPoint,
)
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
    RegisterRequest,
    RegisterResponse,
    TokenPayload,
)
from app.schemas.trade import (
    TradeBase,
    TradeCreate,
    TradeFilters,
    TradeInDB,
    TradeResponse,
    TradeUpdate,
    TradeUpdateQuick,
)
from app.schemas.user import (
    UserBase,
    UserCreate,
    UserResponse,
    UserUpdate,
)

__all__ = [
    # Auth
    "LoginRequest",
    "LoginResponse",
    "RefreshTokenRequest",
    "RefreshTokenResponse",
    "RegisterRequest",
    "RegisterResponse",
    "TokenPayload",
    # Trade
    "TradeBase",
    "TradeCreate",
    "TradeFilters",
    "TradeInDB",
    "TradeResponse",
    "TradeUpdate",
    "TradeUpdateQuick",
    # Analytics
    "AnalyticsSummary",
    "CalendarDay",
    "CalendarResponse",
    "PnLDataPoint",
    "SymbolDistribution",
    "WinRateDataPoint",
    # AI
    "AIInsightRequest",
    "AIInsightResponse",
    "AIReportRequest",
    "AIReportResponse",
    # User
    "UserBase",
    "UserCreate",
    "UserResponse",
    "UserUpdate",
]
