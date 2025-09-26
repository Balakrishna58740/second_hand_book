from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.models.auth import (
    LoginRequest, 
    RegisterRequest, 
    RefreshTokenRequest,
    PasswordChange,
    PasswordResetRequest,
    PasswordReset,
    GoogleAuthRequest,
    LogoutRequest,
    AuthResponse
)
from app.schemas.common import ResponseModel, ErrorResponse, SuccessResponse
from app.services.auth import AuthService
from app.repositories.user import UserRepository
from app.repositories.refresh_token import RefreshTokenRepository
from app.api.v1.dependencies.auth import get_current_user
from app.db.database import get_database

router = APIRouter()
security = HTTPBearer()


async def get_auth_service() -> AuthService:
    """Get authentication service instance"""
    database = await get_database()
    user_repo = UserRepository(database)
    refresh_token_repo = RefreshTokenRepository(database)
    return AuthService(user_repo, refresh_token_repo)


@router.post("/register", response_model=ResponseModel[AuthResponse])
async def register(
    user_data: RegisterRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Register a new user"""
    result = await auth_service.register_user(user_data)
    
    if "error" in result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["error"]
        )
    
    return ResponseModel(
        success=True,
        message="User registered successfully",
        data=result
    )


@router.post("/login", response_model=ResponseModel[AuthResponse])
async def login(
    login_data: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Login user with email and password"""
    result = await auth_service.login_user(login_data)
    
    if "error" in result:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=result["error"]
        )
    
    return ResponseModel(
        success=True,
        message="Login successful",
        data=result
    )


@router.post("/google", response_model=ResponseModel[AuthResponse])
async def google_login(
    google_data: GoogleAuthRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Login or register user with Google OAuth"""
    result = await auth_service.google_login(google_data.id_token)
    
    if "error" in result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["error"]
        )
    
    return ResponseModel(
        success=True,
        message="Google authentication successful",
        data=result
    )


@router.post("/refresh", response_model=ResponseModel[dict])
async def refresh_token(
    refresh_data: RefreshTokenRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Refresh access token using refresh token"""
    result = await auth_service.refresh_access_token(refresh_data.refresh_token)
    
    if "error" in result:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=result["error"]
        )
    
    return ResponseModel(
        success=True,
        message="Token refreshed successfully",
        data=result
    )


@router.post("/logout", response_model=SuccessResponse)
async def logout(
    logout_data: LogoutRequest,
    current_user: dict = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service)
):
    """Logout user by revoking refresh tokens"""
    success = False
    
    if logout_data.refresh_token:
        success = await auth_service.logout_user(refresh_token=logout_data.refresh_token)
    else:
        success = await auth_service.logout_user(user_id=current_user["_id"])
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Logout failed"
        )
    
    return SuccessResponse(message="Logged out successfully")


@router.post("/change-password", response_model=SuccessResponse)
async def change_password(
    password_data: PasswordChange,
    current_user: dict = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service)
):
    """Change user password"""
    result = await auth_service.change_password(
        current_user["_id"],
        password_data.current_password,
        password_data.new_password
    )
    
    if "error" in result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["error"]
        )
    
    return SuccessResponse(message=result["message"])


@router.post("/forgot-password", response_model=SuccessResponse)
async def forgot_password(
    reset_data: PasswordResetRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Request password reset"""
    result = await auth_service.request_password_reset(reset_data.email)
    
    if "error" in result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["error"]
        )
    
    return SuccessResponse(message=result["message"])


@router.post("/reset-password", response_model=SuccessResponse)
async def reset_password(
    reset_data: PasswordReset,
    auth_service: AuthService = Depends(get_auth_service)
):
    """Reset password using reset token"""
    result = await auth_service.reset_password(
        reset_data.token,
        reset_data.new_password
    )
    
    if "error" in result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["error"]
        )
    
    return SuccessResponse(message=result["message"])


@router.get("/me", response_model=ResponseModel[dict])
async def get_current_user_info(
    current_user: dict = Depends(get_current_user)
):
    """Get current user information"""
    user_info = {
        "id": current_user["_id"],
        "email": current_user["email"],
        "name": current_user["name"],
        "phone": current_user.get("phone"),
        "school": current_user.get("school"),
        "class_level": current_user.get("class_level"),
        "location": current_user.get("location"),
        "bio": current_user.get("bio"),
        "profile_image": current_user.get("profile_image"),
        "role": current_user["role"],
        "status": current_user["status"],
        "email_verified": current_user["email_verified"],
        "phone_verified": current_user.get("phone_verified", False),
        "created_at": current_user["created_at"],
        "last_login": current_user.get("last_login"),
        "login_count": current_user.get("login_count", 0)
    }
    
    return ResponseModel(
        success=True,
        message="User information retrieved successfully",
        data=user_info
    )


@router.post("/verify-token", response_model=ResponseModel[dict])
async def verify_access_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    auth_service: AuthService = Depends(get_auth_service)
):
    """Verify if access token is valid"""
    from app.core.security import verify_token
    
    payload = verify_token(credentials.credentials, "access")
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )
    
    return ResponseModel(
        success=True,
        message="Token is valid",
        data={
            "valid": True,
            "user_id": payload.get("user_id"),
            "email": payload.get("sub"),
            "role": payload.get("role"),
            "expires": payload.get("exp")
        }
    )

