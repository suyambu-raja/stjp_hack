"""
Authentication Router - In-Memory Version
==========================================
Handles user registration, login, and profile endpoints without SQL or Firebase.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from typing import Optional

from app.core import decode_access_token
from app.models.user_schemas import (
    UserCreate, 
    UserLogin, 
    UserUpdate, 
    UserResponse, 
    Token
)
from app.services.auth_service import auth_service

router = APIRouter(prefix="/api/auth", tags=["authentication"])

# OAuth2 scheme for token extraction
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


async def get_current_user(
    token: str = Depends(oauth2_scheme)
) -> UserResponse:
    """Dependency to get current authenticated user using in-memory store."""
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    user = auth_service.get_user_by_id(int(user_id))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Convert memory user to response schema
    return UserResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        mobile=user.mobile,
        avatar_url=user.avatar_url,
        is_active=user.is_active,
        is_verified=True
    )


async def get_optional_user(
    token: str = Depends(oauth2_scheme)
) -> Optional[UserResponse]:
    """Dependency to optionally get current user - returns None if not authenticated."""
    if not token:
        return None
    
    try:
        payload = decode_access_token(token)
        if not payload:
            return None
        
        user_id = payload.get("sub")
        if not user_id:
            return None
        
        user = auth_service.get_user_by_id(int(user_id))
        if not user:
            return None
        
        return UserResponse(
            id=user.id,
            email=user.email,
            name=user.name,
            mobile=user.mobile,
            avatar_url=user.avatar_url,
            is_active=user.is_active,
            is_verified=True
        )
    except Exception:
        return None


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserCreate):
    """Register a new user in the in-memory database."""
    user = auth_service.create_user(user_data)
    return auth_service.create_user_token(user)


@router.post("/login", response_model=Token)
async def login(login_data: UserLogin):
    """Login with email and password using in-memory authentication."""
    user = auth_service.authenticate_user(login_data)
    return auth_service.create_user_token(user)


@router.post("/login/form", response_model=Token)
async def login_form(
    form_data: OAuth2PasswordRequestForm = Depends()
):
    """OAuth2 compatible login endpoint (for Swagger UI)."""
    login_data = UserLogin(email=form_data.username, password=form_data.password)
    user = auth_service.authenticate_user(login_data)
    return auth_service.create_user_token(user)


@router.get("/me", response_model=UserResponse)
async def get_profile(current_user: UserResponse = Depends(get_current_user)):
    """Get current user's profile."""
    return current_user


@router.put("/me", response_model=UserResponse)
async def update_profile(
    update_data: UserUpdate,
    current_user: UserResponse = Depends(get_current_user)
):
    """Update current user's profile in the in-memory database."""
    updated_user = auth_service.update_user(current_user.id, update_data)
    
    return UserResponse(
        id=updated_user.id,
        email=updated_user.email,
        name=updated_user.name,
        mobile=updated_user.mobile,
        avatar_url=updated_user.avatar_url,
        is_active=updated_user.is_active,
        is_verified=True
    )


@router.get("/verify")
async def verify_token(current_user: UserResponse = Depends(get_current_user)):
    """Verify if the current token is valid."""
    return {
        "valid": True,
        "user": current_user
    }
