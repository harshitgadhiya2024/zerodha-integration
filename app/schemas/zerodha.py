"""
Zerodha API response schemas
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class HoldingResponse(BaseModel):
    """Schema for individual holding"""
    tradingsymbol: str
    exchange: str
    isin: str
    quantity: int
    average_price: float
    last_price: float
    pnl: float
    
    class Config:
        json_schema_extra = {
            "example": {
                "tradingsymbol": "RELIANCE",
                "exchange": "NSE",
                "isin": "INE002A01018",
                "quantity": 10,
                "average_price": 2450.50,
                "last_price": 2500.00,
                "pnl": 495.00
            }
        }


class PositionResponse(BaseModel):
    """Schema for individual position"""
    tradingsymbol: str
    exchange: str
    quantity: int
    average_price: float
    last_price: float
    pnl: float
    product: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "tradingsymbol": "SBIN",
                "exchange": "NSE",
                "quantity": 50,
                "average_price": 550.00,
                "last_price": 555.00,
                "pnl": 250.00,
                "product": "MIS"
            }
        }


class ProfileResponse(BaseModel):
    """Schema for user profile from Zerodha"""
    user_id: str
    user_name: str
    email: str
    user_type: str
    broker: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "AB1234",
                "user_name": "John Doe",
                "email": "john@example.com",
                "user_type": "individual",
                "broker": "ZERODHA"
            }
        }


class FundsResponse(BaseModel):
    """Schema for funds/margins"""
    available_cash: float
    available_margin: float
    used_margin: float
    
    class Config:
        json_schema_extra = {
            "example": {
                "available_cash": 50000.00,
                "available_margin": 75000.00,
                "used_margin": 25000.00
            }
        }


class OrderResponse(BaseModel):
    """Schema for order details"""
    order_id: str
    tradingsymbol: str
    exchange: str
    transaction_type: str
    quantity: int
    price: float
    status: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "order_id": "220124000000001",
                "tradingsymbol": "INFY",
                "exchange": "NSE",
                "transaction_type": "BUY",
                "quantity": 10,
                "price": 1450.00,
                "status": "COMPLETE"
            }
        }

