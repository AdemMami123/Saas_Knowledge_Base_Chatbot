from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import jwt, JWTError
import bcrypt
from fastapi import Response, Request
from app.core.config import settings
from app.schemas.auth import TokenData

# Cookie configuration
COOKIE_NAME = "access_token"
COOKIE_MAX_AGE = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60  # Convert to seconds


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.API_SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def verify_token(token: str) -> Optional[TokenData]:
    """Verify JWT token and extract data"""
    try:
        payload = jwt.decode(token, settings.API_SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id: str = payload.get("sub")
        email: str = payload.get("email")
        if user_id is None:
            return None
        return TokenData(user_id=user_id, email=email)
    except JWTError:
        return None


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash"""
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))


def get_password_hash(password: str) -> str:
    """Hash a password"""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')


def set_access_token_cookie(response: Response, token: str) -> None:
    """Set JWT token in HTTP-only cookie"""
    # For development: no explicit domain, let it match the request origin
    # This allows the cookie to work with both localhost and 127.0.0.1
    # For production: secure=True with HTTPS required
    is_production = False  # You can get this from settings
    
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=COOKIE_MAX_AGE,
        httponly=True,
        secure=False,  # HTTP in development
        samesite="lax",  # Safe default for same-site requests
        path="/",
        # Don't specify domain - let it default to the request origin
    )


def get_token_from_cookie(request: Request) -> Optional[str]:
    """Extract JWT token from cookie"""
    return request.cookies.get(COOKIE_NAME)


def clear_access_token_cookie(response: Response) -> None:
    """Clear the access token cookie"""
    is_production = False  # You can get this from settings
    
    response.delete_cookie(
        key=COOKIE_NAME,
        path="/",
        httponly=True,
        secure=False,
        samesite="lax",
        # Don't specify domain - let it default to the request origin
    )
