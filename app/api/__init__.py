"""
API routers
"""
from app.api.auth import router as auth_router
from app.api.zerodha import router as zerodha_router

__all__ = ["auth_router", "zerodha_router"]

