from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError

from app.core.security import verify_token
from app.core.config import settings
from app.models.user import UserRole
from app.repositories.user import UserRepository
from app.db.database import get_database

security = HTTPBearer()


async def get_user_repository() -> UserRepository:
    """Get user repository instance"""
    database = await get_database()
    return UserRepository(database)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    user_repo: UserRepository = Depends(get_user_repository)
):
    """Get current authenticated user"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        # Verify token
        payload = verify_token(credentials.credentials, "access")
        if payload is None:
            raise credentials_exception
        
        user_id: str = payload.get("user_id")
        if user_id is None:
            raise credentials_exception
        
        # Get user from database
        user = await user_repo.get_by_id(user_id)
        if user is None:
            raise credentials_exception
        
        # Check if user is active
        if user.get("status") != "active":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is not active"
            )
        
        return user
        
    except JWTError:
        raise credentials_exception


async def get_current_active_user(
    current_user: dict = Depends(get_current_user)
):
    """Get current active user"""
    if current_user.get("status") != "active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Inactive user"
        )
    return current_user


async def get_current_admin_user(
    current_user: dict = Depends(get_current_user)
):
    """Get current admin user"""
    if current_user.get("role") != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    return current_user


async def get_optional_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    user_repo: UserRepository = Depends(get_user_repository)
) -> Optional[dict]:
    """Get current user if token is provided (optional authentication)"""
    if not credentials:
        return None
    
    try:
        # Verify token
        payload = verify_token(credentials.credentials, "access")
        if payload is None:
            return None
        
        user_id: str = payload.get("user_id")
        if user_id is None:
            return None
        
        # Get user from database
        user = await user_repo.get_by_id(user_id)
        if user is None or user.get("status") != "active":
            return None
        
        return user
        
    except Exception:
        return None


class RoleChecker:
    """Role-based access control dependency"""
    
    def __init__(self, allowed_roles: list[UserRole]):
        self.allowed_roles = allowed_roles
    
    def __call__(self, current_user: dict = Depends(get_current_user)):
        if current_user.get("role") not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        return current_user


# Pre-defined role checkers
require_admin = RoleChecker([UserRole.ADMIN])
require_student = RoleChecker([UserRole.STUDENT])
require_any_role = RoleChecker([UserRole.ADMIN, UserRole.STUDENT])


def verify_user_access(resource_user_id: str, current_user: dict) -> bool:
    """Verify if current user can access resource belonging to another user"""
    # Admin can access any resource
    if current_user.get("role") == UserRole.ADMIN:
        return True
    
    # User can access their own resources
    if current_user.get("_id") == resource_user_id:
        return True
    
    return False


def require_user_access(resource_user_id: str):
    """Dependency to require user access to resource"""
    def check_access(current_user: dict = Depends(get_current_user)):
        if not verify_user_access(resource_user_id, current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions to access this resource"
            )
        return current_user
    
    return check_access

