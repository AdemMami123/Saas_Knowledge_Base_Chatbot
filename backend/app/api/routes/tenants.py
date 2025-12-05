"""Tenant management routes"""
from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Response, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.models import User, Tenant, Membership, UserRole, Plan
from app.schemas.tenant import (
    TenantCreate,
    TenantUpdate,
    TenantResponse,
    TenantListResponse,
    SwitchTenantRequest
)
from app.api.dependencies import get_current_user, get_current_tenant
import re

router = APIRouter()


def create_slug(name: str, base_slug: str = None) -> str:
    """Create a URL-friendly slug from a name"""
    if base_slug:
        return base_slug
    slug = name.lower()
    slug = re.sub(r'[^a-z0-9]+', '-', slug)
    slug = slug.strip('-')
    return slug


@router.post("", response_model=TenantResponse, status_code=status.HTTP_201_CREATED)
async def create_tenant(
    tenant_data: TenantCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new tenant and assign the current user as owner.
    """
    # Generate slug
    tenant_slug = create_slug(tenant_data.name, tenant_data.slug)
    
    # Check if slug is already taken
    result = await db.execute(
        select(Tenant).where(Tenant.slug == tenant_slug)
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Slug '{tenant_slug}' is already taken"
        )
    
    # Get the free plan by default
    result = await db.execute(
        select(Plan).where(Plan.name == "free")
    )
    free_plan = result.scalar_one_or_none()
    
    if not free_plan:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Default plan not found"
        )
    
    # Create tenant
    new_tenant = Tenant(
        name=tenant_data.name,
        slug=tenant_slug,
        plan_id=free_plan.id
    )
    db.add(new_tenant)
    await db.flush()
    
    # Assign current user as owner
    membership = Membership(
        user_id=current_user.id,
        tenant_id=new_tenant.id,
        role="OWNER"  # Use string instead of enum
    )
    db.add(membership)
    
    await db.commit()
    await db.refresh(new_tenant)
    
    return TenantResponse(
        id=str(new_tenant.id),
        name=new_tenant.name,
        slug=new_tenant.slug,
        plan_id=str(new_tenant.plan_id),
        is_active=new_tenant.is_active,
        created_at=new_tenant.created_at,
        user_role="OWNER"
    )


@router.get("", response_model=TenantListResponse)
async def list_user_tenants(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List all tenants that the current user belongs to.
    """
    # Get all memberships for the current user
    result = await db.execute(
        select(Membership, Tenant)
        .join(Tenant, Membership.tenant_id == Tenant.id)
        .where(
            Membership.user_id == current_user.id,
            Tenant.is_active == True
        )
        .order_by(Membership.created_at)
    )
    
    memberships_tenants = result.all()
    
    tenants = []
    for membership, tenant in memberships_tenants:
        tenants.append(
            TenantResponse(
                id=str(tenant.id),
                name=tenant.name,
                slug=tenant.slug,
                plan_id=str(tenant.plan_id),
                is_active=tenant.is_active,
                created_at=tenant.created_at,
                user_role=membership.role  # role is already a string
            )
        )
    
    return TenantListResponse(tenants=tenants)


@router.get("/current", response_model=TenantResponse)
async def get_current_tenant_info(
    current_user: User = Depends(get_current_user),
    current_tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db)
):
    """
    Get information about the current tenant (from X-Tenant-ID header).
    """
    # Get user's role in this tenant
    result = await db.execute(
        select(Membership).where(
            Membership.user_id == current_user.id,
            Membership.tenant_id == current_tenant.id
        )
    )
    membership = result.scalar_one_or_none()
    
    return TenantResponse(
        id=str(current_tenant.id),
        name=current_tenant.name,
        slug=current_tenant.slug,
        plan_id=str(current_tenant.plan_id),
        is_active=current_tenant.is_active,
        created_at=current_tenant.created_at,
        user_role=membership.role if membership else None  # role is already a string
    )


@router.post("/switch", response_model=TenantResponse)
async def switch_tenant(
    switch_data: SwitchTenantRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Validate that the user has access to the target tenant.
    This doesn't actually "switch" anything server-side - the frontend
    will update the X-Tenant-ID header for subsequent requests.
    """
    try:
        tenant_id = UUID(switch_data.tenant_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid tenant ID format"
        )
    
    # Check if user has access to this tenant
    result = await db.execute(
        select(Membership, Tenant)
        .join(Tenant, Membership.tenant_id == Tenant.id)
        .where(
            Membership.user_id == current_user.id,
            Membership.tenant_id == tenant_id,
            Tenant.is_active == True
        )
    )
    
    membership_tenant = result.first()
    
    if not membership_tenant:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have access to this tenant"
        )
    
    membership, tenant = membership_tenant
    
    return TenantResponse(
        id=str(tenant.id),
        name=tenant.name,
        slug=tenant.slug,
        plan_id=str(tenant.plan_id),
        is_active=tenant.is_active,
        created_at=tenant.created_at,
        user_role=membership.role  # role is already a string
    )


@router.get("/{tenant_id}", response_model=TenantResponse)
async def get_tenant(
    tenant_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get information about a specific tenant (must be a member).
    """
    try:
        tenant_uuid = UUID(tenant_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid tenant ID format"
        )
    
    # Check if user has access
    result = await db.execute(
        select(Membership, Tenant)
        .join(Tenant, Membership.tenant_id == Tenant.id)
        .where(
            Membership.user_id == current_user.id,
            Membership.tenant_id == tenant_uuid
        )
    )
    
    membership_tenant = result.first()
    
    if not membership_tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found or access denied"
        )
    
    membership, tenant = membership_tenant
    
    return TenantResponse(
        id=str(tenant.id),
        name=tenant.name,
        slug=tenant.slug,
        plan_id=str(tenant.plan_id),
        is_active=tenant.is_active,
        created_at=tenant.created_at,
        user_role=membership.role  # role is already a string
    )


@router.patch("/{tenant_id}", response_model=TenantResponse)
async def update_tenant(
    tenant_id: str,
    tenant_data: TenantUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update tenant information. Requires ADMIN or OWNER role.
    """
    try:
        tenant_uuid = UUID(tenant_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid tenant ID format"
        )
    
    # Check if user has access and proper role
    result = await db.execute(
        select(Membership, Tenant)
        .join(Tenant, Membership.tenant_id == Tenant.id)
        .where(
            Membership.user_id == current_user.id,
            Membership.tenant_id == tenant_uuid
        )
    )
    
    membership_tenant = result.first()
    
    if not membership_tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found or access denied"
        )
    
    membership, tenant = membership_tenant
    
    # Check if user has admin or owner role
    if membership.role not in ["ADMIN", "OWNER"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Requires ADMIN or OWNER role to update tenant"
        )
    
    # Update tenant
    if tenant_data.name is not None:
        tenant.name = tenant_data.name
    
    await db.commit()
    await db.refresh(tenant)
    
    return TenantResponse(
        id=str(tenant.id),
        name=tenant.name,
        slug=tenant.slug,
        plan_id=str(tenant.plan_id),
        is_active=tenant.is_active,
        created_at=tenant.created_at,
        user_role=membership.role  # role is already a string
    )
