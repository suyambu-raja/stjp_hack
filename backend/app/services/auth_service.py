"""
Authentication Service - In-Memory Version
==========================================
Handles user registration and login using MemoryDB (No SQL, No Firebase).
"""
from typing import Optional
from fastapi import HTTPException, status

from app.services.memory_db import get_memory_db, User as MemoryUser
from app.models.user_schemas import UserCreate, UserLogin, UserUpdate, UserResponse
from app.core import verify_password, get_password_hash, create_access_token


class AuthService:
    """Service for handling authentication operations using In-Memory storage."""
    
    def __init__(self):
        self.db = get_memory_db()
    
    def get_user_by_email(self, email: str) -> Optional[MemoryUser]:
        """Get a user by email."""
        return self.db.get_user_by_email(email)
    
    def get_user_by_id(self, user_id: int) -> Optional[MemoryUser]:
        """Get a user by ID."""
        return self.db.get_user_by_id(user_id)
    
    def create_user(self, user_data: UserCreate) -> MemoryUser:
        """Create a new user."""
        # Check if passwords match
        if user_data.password != user_data.confirm_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Passwords do not match"
            )
        
        # Check if user already exists
        existing_user = self.get_user_by_email(user_data.email)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Create new user in MemoryDB
        hashed_password = get_password_hash(user_data.password)
        user = self.db.create_user(
            email=user_data.email,
            name=user_data.name,
            mobile=user_data.mobile,
            hashed_password=hashed_password
        )
        
        return user
    
    def authenticate_user(self, login_data: UserLogin) -> MemoryUser:
        """Authenticate a user and return the user object."""
        user = self.get_user_by_email(login_data.email)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
                headers={"WWW-Authenticate": "Bearer"}
            )
        
        if not verify_password(login_data.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
                headers={"WWW-Authenticate": "Bearer"}
            )
        
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is disabled"
            )
        
        return user
    
    def create_user_token(self, user: MemoryUser) -> dict:
        """Create access token for a user."""
        token_data = {
            "sub": str(user.id),
            "email": user.email
        }
        access_token = create_access_token(token_data)
        
        # Map MemoryUser to UserResponse schema
        user_resp = UserResponse(
            id=user.id,
            email=user.email,
            name=user.name,
            mobile=user.mobile,
            avatar_url=user.avatar_url,
            is_active=user.is_active,
            is_verified=True,
            created_at=None, # In-memory avoids complex date types for simplicity
            updated_at=None
        )
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": user_resp
        }
    
    def update_user(self, user_id: int, update_data: UserUpdate) -> MemoryUser:
        """Update user profile."""
        user = self.get_user_by_id(user_id)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Update in-memory object
        if update_data.name is not None:
            user.name = update_data.name
        if update_data.mobile is not None:
            user.mobile = update_data.mobile
        if update_data.avatar_url is not None:
            user.avatar_url = update_data.avatar_url
        
        return user


# Singleton instance
auth_service = AuthService()
