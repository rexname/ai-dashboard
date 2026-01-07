"""
API routes module for the Trading Journal Dashboard.

Organizes API endpoints into logical router groups:
- auth: Authentication and user management
- trades: Trade CRUD operations
- analytics: Dashboard statistics and charts
- ai: AI-powered insights and reports
- calendar: Calendar view endpoints
"""

from fastapi import APIRouter

from app.api.routes import ai, analytics, auth, calendar, trades

# Main API router that aggregates all route modules
api_router = APIRouter()

# Include all route modules with their prefixes and tags
api_router.include_router(
    auth.router,
    prefix="/auth",
    tags=["Authentication"],
)

api_router.include_router(
    trades.router,
    prefix="/trades",
    tags=["Trades"],
)

api_router.include_router(
    analytics.router,
    prefix="/analytics",
    tags=["Analytics"],
)

api_router.include_router(
    calendar.router,
    prefix="/calendar",
    tags=["Calendar"],
)

api_router.include_router(
    ai.router,
    prefix="/ai",
    tags=["AI Insights"],
)

__all__ = ["api_router"]
