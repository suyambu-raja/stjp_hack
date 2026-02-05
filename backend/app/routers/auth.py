"""
Authentication Router - Handles user registration, login, and profile endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core import get_db, decode_access_token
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
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> UserResponse:
    """Dependency to get current authenticated user."""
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
    
    user = auth_service.get_user_by_id(db, int(user_id))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return UserResponse.model_validate(user)


async def get_optional_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> UserResponse | None:
    """Dependency to get current user if authenticated (optional)."""
    if not token:
        return None
    
    try:
        return await get_current_user(token, db)
    except HTTPException:
        return None


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """
    Register a new user.
    
    - **email**: User's email address (must be unique)
    - **name**: User's full name
    - **mobile**: User's mobile number (optional)
    - **password**: User's password (min 6 characters)
    - **confirm_password**: Must match password
    """
    user = auth_service.create_user(db, user_data)
    return auth_service.create_user_token(user)


@router.post("/login", response_model=Token)
async def login(login_data: UserLogin, db: Session = Depends(get_db)):
    """
    Login with email and password.
    
    Returns a JWT access token and user information.
    """
    user = auth_service.authenticate_user(db, login_data)
    return auth_service.create_user_token(user)


@router.post("/login/form", response_model=Token)
async def login_form(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """
    OAuth2 compatible login endpoint (for Swagger UI).
    
    Use this for testing in the API docs.
    """
    login_data = UserLogin(email=form_data.username, password=form_data.password)
    user = auth_service.authenticate_user(db, login_data)
    return auth_service.create_user_token(user)


@router.get("/me", response_model=UserResponse)
async def get_profile(current_user: UserResponse = Depends(get_current_user)):
    """
    Get current user's profile.
    
    Requires authentication.
    """
    return current_user


@router.put("/me", response_model=UserResponse)
async def update_profile(
    update_data: UserUpdate,
    current_user: UserResponse = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update current user's profile.
    
    Requires authentication.
    """
    updated_user = auth_service.update_user(db, current_user.id, update_data)
    return UserResponse.model_validate(updated_user)


@router.get("/verify")
async def verify_token(current_user: UserResponse = Depends(get_current_user)):
    """
    Verify if the current token is valid.
    
    Returns user info if token is valid.
    """
    return {
        "valid": True,
        "user": current_user
    }
