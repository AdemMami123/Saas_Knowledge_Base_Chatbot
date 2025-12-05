"""Pydantic schemas for Tenant models"""
from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class TenantBase(BaseModel):
    """Base tenant schema"""
    name: str = Field(..., min_length=1, max_length=100)


class TenantCreate(TenantBase):
    """Schema for tenant creation"""
    slug: Optional[str] = Field(None, min_length=1, max_length=100, pattern=r'^[a-z0-9-]+$')


class TenantUpdate(BaseModel):
    """Schema for tenant update"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)


class TenantResponse(TenantBase):
    """Schema for tenant response"""
    id: str
    slug: str
    plan_id: str
    is_active: bool
    created_at: datetime
    user_role: Optional[str] = None  # Role of the current user in this tenant
    
    model_config = ConfigDict(from_attributes=True)


class TenantListResponse(BaseModel):
    """Schema for listing tenants"""
    tenants: List[TenantResponse]


class SwitchTenantRequest(BaseModel):
    """Schema for switching tenant"""
    tenant_id: str = Field(..., description="Tenant ID to switch to")
