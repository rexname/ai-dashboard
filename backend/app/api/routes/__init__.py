"""
API routes module.

Contains route handlers organized by domain:
- auth: Authentication endpoints (register, login, refresh)
- trades: Trade CRUD endpoints
- analytics: Dashboard statistics and charts
- calendar: Calendar view endpoints
- ai: AI-powered insights and reports
"""

from app.api.routes import ai, analytics, auth, calendar, trades

__all__ = [
    "auth",
    "trades",
    "analytics",
    "calendar",
    "ai",
]
