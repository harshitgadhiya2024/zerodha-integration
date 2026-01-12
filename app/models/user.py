"""
User database model
"""
from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel, EmailStr, Field, field_validator
from pydantic_core import core_schema
from bson import ObjectId


class PyObjectId(ObjectId):
    @classmethod
    def __get_pydantic_core_schema__(cls, source_type: Any, handler):
        return core_schema.union_schema(
            [
                core_schema.is_instance_schema(ObjectId),
                core_schema.chain_schema(
                    [
                        core_schema.str_schema(),
                        core_schema.no_info_plain_validator_function(cls.validate),
                    ]
                ),
            ],
            serialization=core_schema.plain_serializer_function_ser_schema(
                lambda x: str(x)
            ),
        )

    @classmethod
    def validate(cls, v):
        if isinstance(v, ObjectId):
            return v
        if isinstance(v, str):
            if ObjectId.is_valid(v):
                return ObjectId(v)
        raise ValueError("Invalid ObjectId")

    @classmethod
    def __get_pydantic_json_schema__(cls, core_schema, handler):
        return {"type": "string"}


class UserInDB(BaseModel):
    """User model for database storage"""
    id: Optional[PyObjectId] = Field(default_factory=PyObjectId, alias="_id")
    user_id: str = Field(..., description="Unique user identifier")
    username: str = Field(..., description="Username for login")
    email: EmailStr = Field(..., description="User email address")
    phone_number: str = Field(..., description="User phone number")
    hashed_password: str = Field(..., description="Hashed password")

    # Zerodha credentials (encrypted in production)
    zerodha_user_id: str = Field(..., description="Zerodha user ID")
    zerodha_password: str = Field(..., description="Zerodha login password (encrypted)")
    zerodha_totp_secret: str = Field(..., description="Zerodha TOTP secret")
    zerodha_api_key: str = Field(..., description="Zerodha API key")
    zerodha_api_secret: str = Field(..., description="Zerodha API secret")
    zerodha_access_token: Optional[str] = Field(None, description="Zerodha access token")
    zerodha_request_token: Optional[str] = Field(None, description="Zerodha request token")
    zerodha_token_generated_at: Optional[datetime] = Field(None, description="Token generation timestamp")
    zerodha_token_expires_at: Optional[datetime] = Field(None, description="Token expiration timestamp")

    # Metadata
    is_active: bool = Field(default=True, description="User account status")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_login: Optional[datetime] = None
    
    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
        json_schema_extra = {
            "example": {
                "user_id": "user_123456",
                "username": "john_doe",
                "email": "john@example.com",
                "phone_number": "+919876543210",
                "zerodha_api_key": "your_api_key",
                "zerodha_api_secret": "your_api_secret",
            }
        }

