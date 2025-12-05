"""Authentication routes"""
from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    verify_password,
    get_password_hash,
    set_access_token_cookie,
    clear_access_token_cookie
)
from app.db.session import get_db
from app.db.models import User, Tenant, Membership, UserRole, Plan
from app.schemas.user import UserCreate, UserLogin, UserResponse
from app.schemas.auth import AuthResponse
from app.api.dependencies import get_current_user
import re

router = APIRouter()


def create_slug(name: str) -> str:
    """Create a URL-friendly slug from a name"""
    slug = name.lower()
    slug = re.sub(r'[^a-z0-9]+', '-', slug)
    slug = slug.strip('-')
    return slug


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    response: Response,
    db: AsyncSession = Depends(get_db)
):
    """
    Register a new user with email and password.
    Creates a default tenant for the user and assigns them as owner.
    Sets JWT token in HTTP-only cookie.
    """
    # Check if user already exists
    result = await db.execute(
        select(User).where(User.email == user_data.email)
    )
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create user
    hashed_password = get_password_hash(user_data.password)
    new_user = User(
        email=user_data.email,
        full_name=user_data.full_name,
        hashed_password=hashed_password,
        auth_provider="email"
    )
    db.add(new_user)
    await db.flush()  # Get user ID
    
    # Get the free plan
    result = await db.execute(
        select(Plan).where(Plan.name == "free")
    )
    free_plan = result.scalar_one_or_none()
    
    if not free_plan:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Default plan not found. Please contact support."
        )
    
    # Create default tenant for user
    tenant_name = f"{user_data.full_name}'s Workspace"
    tenant_slug = create_slug(tenant_name)
    
    # Ensure slug is unique
    counter = 1
    original_slug = tenant_slug
    while True:
        result = await db.execute(
            select(Tenant).where(Tenant.slug == tenant_slug)
        )
        if result.scalar_one_or_none() is None:
            break
        tenant_slug = f"{original_slug}-{counter}"
        counter += 1
    
    new_tenant = Tenant(
        name=tenant_name,
        slug=tenant_slug,
        plan_id=free_plan.id
    )
    db.add(new_tenant)
    await db.flush()  # Get tenant ID
    
    # Create membership (assign user as owner)
    membership = Membership(
        user_id=new_user.id,
        tenant_id=new_tenant.id,
        role="OWNER"  # Use string instead of enum
    )
    db.add(membership)
    
    await db.commit()
    await db.refresh(new_user)
    await db.refresh(new_tenant)
    
    # Create JWT token
    access_token = create_access_token(
        data={"sub": str(new_user.id), "email": new_user.email}
    )
    
    # Set cookie
    set_access_token_cookie(response, access_token)
    
    return AuthResponse(
        message="Registration successful",
        user={
            "id": str(new_user.id),
            "email": new_user.email,
            "full_name": new_user.full_name
        },
        tenant={
            "id": str(new_tenant.id),
            "name": new_tenant.name,
            "slug": new_tenant.slug,
            "role": UserRole.OWNER.value
        }
    )


@router.post("/login", response_model=AuthResponse)
async def login(
    credentials: UserLogin,
    response: Response,
    db: AsyncSession = Depends(get_db)
):
    """
    Authenticate user with email and password.
    Sets JWT token in HTTP-only cookie.
    """
    # Find user
    result = await db.execute(
        select(User).where(User.email == credentials.email)
    )
    user = result.scalar_one_or_none()
    
    if not user or not user.hashed_password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    
    # Verify password
    if not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive"
        )
    
    # Get user's first tenant (for convenience)
    result = await db.execute(
        select(Membership, Tenant)
        .join(Tenant, Membership.tenant_id == Tenant.id)
        .where(Membership.user_id == user.id, Tenant.is_active == True)
        .order_by(Membership.created_at)
        .limit(1)
    )
    membership_tenant = result.first()
    
    default_tenant = None
    if membership_tenant:
        membership, tenant = membership_tenant
        default_tenant = {
            "id": str(tenant.id),
            "name": tenant.name,
            "slug": tenant.slug,
            "role": membership.role  # role is now a string, not enum
        }
    
    # Create JWT token
    access_token = create_access_token(
        data={"sub": str(user.id), "email": user.email}
    )
    
    # Set cookie
    set_access_token_cookie(response, access_token)
    
    return AuthResponse(
        message="Login successful",
        user={
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name
        },
        tenant=default_tenant
    )


@router.post("/logout")
async def logout(response: Response):
    """
    Logout user by clearing the access token cookie.
    """
    clear_access_token_cookie(response)
    return {"message": "Logout successful"}


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    Get current authenticated user's information.
    Requires valid JWT token in cookie.
    """
    return UserResponse(
        id=str(current_user.id),
        email=current_user.email,
        full_name=current_user.full_name,
        is_active=current_user.is_active,
        created_at=current_user.created_at
    )
