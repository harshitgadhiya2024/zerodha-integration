"""
User API schemas (request/response models)
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, validator
import re


class UserRegisterRequest(BaseModel):
    """Schema for user registration request"""
    username: str = Field(..., min_length=3, max_length=50, description="Username for login")
    password: str = Field(..., min_length=8, description="Password (min 8 characters)")
    email: EmailStr = Field(..., description="User email address")
    phone_number: str = Field(..., description="User phone number")

    # Zerodha credentials
    zerodha_user_id: str = Field(..., description="Zerodha user ID (e.g., AB1234)")
    zerodha_password: str = Field(..., description="Zerodha login password")
    zerodha_totp_secret: str = Field(..., description="Zerodha TOTP secret key")
    api_key: str = Field(..., description="Zerodha API key")
    api_secret: str = Field(..., description="Zerodha API secret")

    @validator('phone_number')
    def validate_phone(cls, v):
        # Basic phone validation (can be customized)
        if not re.match(r'^\+?[1-9]\d{9,14}$', v.replace(' ', '').replace('-', '')):
            raise ValueError('Invalid phone number format')
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "username": "john_doe",
                "password": "SecurePass123!",
                "email": "john@example.com",
                "phone_number": "+919876543210",
                "zerodha_user_id": "AB1234",
                "zerodha_password": "zerodha_password",
                "zerodha_totp_secret": "ABCD1234EFGH5678",
                "api_key": "your_zerodha_api_key",
                "api_secret": "your_zerodha_api_secret"
            }
        }


class UserLoginRequest(BaseModel):
    """Schema for user login request"""
    username: str = Field(..., description="Username")
    password: str = Field(..., description="Password")
    
    class Config:
        json_schema_extra = {
            "example": {
                "username": "john_doe",
                "password": "SecurePass123!"
            }
        }


class UserResponse(BaseModel):
    """Schema for user response (without sensitive data)"""
    user_id: str
    username: str
    email: EmailStr
    phone_number: str
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "user_123456",
                "username": "john_doe",
                "email": "john@example.com",
                "phone_number": "+919876543210",
                "is_active": True,
                "created_at": "2024-01-01T00:00:00",
                "last_login": "2024-01-15T10:30:00"
            }
        }


class TokenResponse(BaseModel):
    """Schema for JWT token response"""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
    
    class Config:
        json_schema_extra = {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "user": {
                    "user_id": "user_123456",
                    "username": "john_doe",
                    "email": "john@example.com",
                    "phone_number": "+919876543210",
                    "is_active": True,
                    "created_at": "2024-01-01T00:00:00"
                }
            }
        }


class ZerodhaAuthCallbackRequest(BaseModel):
    """Schema for Zerodha authentication callback"""
    request_token: str = Field(..., description="Request token from Zerodha callback")
    
    class Config:
        json_schema_extra = {
            "example": {
                "request_token": "abc123xyz456"
            }
        }

