"""Pydantic schemas for Authentication"""
from typing import Optional
from pydantic import BaseModel


class Token(BaseModel):
    """Schema for token response"""
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """Schema for token data"""
    user_id: Optional[str] = None
    email: Optional[str] = None


class AuthResponse(BaseModel):
    """Schema for authentication response"""
    message: str
    user: dict
    tenant: Optional[dict] = None
