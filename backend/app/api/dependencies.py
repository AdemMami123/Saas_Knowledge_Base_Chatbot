"""Authentication and tenant dependencies"""
from typing import Optional
from uuid import UUID
from fastapi import Depends, HTTPException, status, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_token_from_cookie, verify_token
from app.db.session import get_db
from app.db.models import User, Tenant, Membership, UserRole
from app.schemas.auth import TokenData


async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Extract JWT from cookie, verify it, and return current user.
    Raises 401 if token is missing or invalid.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    # Get token from cookie
    token = get_token_from_cookie(request)
    if not token:
        raise credentials_exception
    
    # Verify token
    token_data: Optional[TokenData] = verify_token(token)
    if token_data is None or token_data.user_id is None:
        raise credentials_exception
    
    # Get user from database
    try:
        user_id = UUID(token_data.user_id)
    except ValueError:
        raise credentials_exception
    
    result = await db.execute(
        select(User).where(User.id == user_id, User.is_active == True)
    )
    user = result.scalar_one_or_none()
    
    if user is None:
        raise credentials_exception
    
    return user


async def get_current_tenant(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Tenant:
    """
    Extract X-Tenant-ID header, verify user has access, and return tenant.
    Raises 400 if header is missing, 403 if user doesn't have access.
    """
    tenant_id_str = request.headers.get("X-Tenant-ID")
    
    if not tenant_id_str:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="X-Tenant-ID header is required"
        )
    
    try:
        tenant_id = UUID(tenant_id_str)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid tenant ID format"
        )
    
    # Check if user has access to this tenant
    result = await db.execute(
        select(Membership).where(
            Membership.user_id == current_user.id,
            Membership.tenant_id == tenant_id
        )
    )
    membership = result.scalar_one_or_none()
    
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have access to this tenant"
        )
    
    # Get the tenant
    result = await db.execute(
        select(Tenant).where(
            Tenant.id == tenant_id,
            Tenant.is_active == True
        )
    )
    tenant = result.scalar_one_or_none()
    
    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found or inactive"
        )
    
    return tenant


async def get_current_user_with_tenant(
    request: Request,
    db: AsyncSession = Depends(get_db)
) -> tuple[User, Tenant]:
    """
    Get both current user and tenant in a single dependency.
    This is a convenience function for endpoints that need both.
    """
    # Get user
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    token = get_token_from_cookie(request)
    if not token:
        raise credentials_exception
    
    token_data: Optional[TokenData] = verify_token(token)
    if token_data is None or token_data.user_id is None:
        raise credentials_exception
    
    try:
        user_id = UUID(token_data.user_id)
    except ValueError:
        raise credentials_exception
    
    result = await db.execute(
        select(User).where(User.id == user_id, User.is_active == True)
    )
    user = result.scalar_one_or_none()
    
    if user is None:
        raise credentials_exception
    
    # Get tenant
    tenant_id_str = request.headers.get("X-Tenant-ID")
    
    if not tenant_id_str:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="X-Tenant-ID header is required"
        )
    
    try:
        tenant_id = UUID(tenant_id_str)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid tenant ID format"
        )
    
    # Check membership
    result = await db.execute(
        select(Membership).where(
            Membership.user_id == user.id,
            Membership.tenant_id == tenant_id
        )
    )
    membership = result.scalar_one_or_none()
    
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have access to this tenant"
        )
    
    # Get tenant
    result = await db.execute(
        select(Tenant).where(
            Tenant.id == tenant_id,
            Tenant.is_active == True
        )
    )
    tenant = result.scalar_one_or_none()
    
    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found or inactive"
        )
    
    return user, tenant


async def get_optional_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db)
) -> Optional[User]:
    """
    Optional version of get_current_user - returns None if not authenticated.
    Use for endpoints that work with or without authentication.
    """
    token = get_token_from_cookie(request)
    if not token:
        return None
    
    token_data: Optional[TokenData] = verify_token(token)
    if token_data is None or token_data.user_id is None:
        return None
    
    try:
        user_id = UUID(token_data.user_id)
    except ValueError:
        return None
    
    result = await db.execute(
        select(User).where(User.id == user_id, User.is_active == True)
    )
    return result.scalar_one_or_none()


async def require_tenant_role(
    required_role: UserRole,
    current_user: User = Depends(get_current_user),
    current_tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db)
) -> Membership:
    """
    Require user to have a specific role or higher in the current tenant.
    Role hierarchy: MEMBER < ADMIN < OWNER
    """
    result = await db.execute(
        select(Membership).where(
            Membership.user_id == current_user.id,
            Membership.tenant_id == current_tenant.id
        )
    )
    membership = result.scalar_one_or_none()
    
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Check role hierarchy
    role_hierarchy = {
        UserRole.MEMBER: 1,
        UserRole.ADMIN: 2,
        UserRole.OWNER: 3
    }
    
    user_role_level = role_hierarchy.get(membership.role, 0)
    required_role_level = role_hierarchy.get(required_role, 999)
    
    if user_role_level < required_role_level:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Requires {required_role.value} role or higher"
        )
    
    return membership
