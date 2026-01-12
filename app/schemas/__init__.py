"""
API schemas
"""
from app.schemas.user import (
    UserRegisterRequest,
    UserLoginRequest,
    UserResponse,
    TokenResponse,
    ZerodhaAuthCallbackRequest
)
from app.schemas.zerodha import (
    HoldingResponse,
    PositionResponse,
    ProfileResponse,
    FundsResponse,
    OrderResponse
)

__all__ = [
    "UserRegisterRequest",
    "UserLoginRequest",
    "UserResponse",
    "TokenResponse",
    "ZerodhaAuthCallbackRequest",
    "HoldingResponse",
    "PositionResponse",
    "ProfileResponse",
    "FundsResponse",
    "OrderResponse"
]

