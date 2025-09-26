from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from google.auth.transport import requests
from google.oauth2 import id_token
import logging

from app.core.security import (
    verify_password, 
    get_password_hash, 
    create_access_token, 
    create_refresh_token,
    verify_token,
    generate_password_reset_token,
    verify_password_reset_token
)
from app.core.config import settings
from app.models.user import UserCreate, UserInDB, GoogleUserInfo
from app.models.auth import Token, LoginRequest, RegisterRequest
from app.repositories.user import UserRepository
from app.repositories.refresh_token import RefreshTokenRepository

logger = logging.getLogger(__name__)


class AuthService:
    def __init__(self, user_repo: UserRepository, refresh_token_repo: RefreshTokenRepository):
        self.user_repo = user_repo
        self.refresh_token_repo = refresh_token_repo

    async def register_user(self, user_data: RegisterRequest) -> Optional[Dict[str, Any]]:
        """Register a new user"""
        try:
            # Check if user already exists
            existing_user = await self.user_repo.get_by_email(user_data.email)
            if existing_user:
                return {"error": "User with this email already exists"}

            # Check phone if provided
            if user_data.phone:
                existing_phone = await self.user_repo.get_by_phone(user_data.phone)
                if existing_phone:
                    return {"error": "User with this phone number already exists"}

            # Hash password
            hashed_password = get_password_hash(user_data.password)

            # Create user
            user_create = UserCreate(**user_data.dict())
            user_id = await self.user_repo.create_user(user_create, hashed_password)
            
            if not user_id:
                return {"error": "Failed to create user"}

            # Get created user
            user = await self.user_repo.get_by_id(user_id)
            if not user:
                return {"error": "Failed to retrieve created user"}

            # Generate tokens
            tokens = await self._generate_tokens(user)
            
            # Update login info
            await self.user_repo.update_login_info(user_id)

            return {
                "user": self._format_user_response(user),
                "tokens": tokens,
                "message": "User registered successfully"
            }

        except Exception as e:
            logger.error(f"Error registering user: {e}")
            return {"error": "Registration failed"}

    async def login_user(self, login_data: LoginRequest) -> Optional[Dict[str, Any]]:
        """Login user with email and password"""
        try:
            # Get user by email
            user = await self.user_repo.get_by_email(login_data.email)
            if not user:
                return {"error": "Invalid email or password"}

            # Check if user is active
            if user.get("status") != "active":
                return {"error": "Account is not active"}

            # Verify password
            if not verify_password(login_data.password, user["hashed_password"]):
                return {"error": "Invalid email or password"}

            # Generate tokens
            tokens = await self._generate_tokens(user)
            
            # Update login info
            await self.user_repo.update_login_info(user["_id"])

            return {
                "user": self._format_user_response(user),
                "tokens": tokens,
                "message": "Login successful"
            }

        except Exception as e:
            logger.error(f"Error logging in user: {e}")
            return {"error": "Login failed"}

    async def google_login(self, id_token_str: str) -> Optional[Dict[str, Any]]:
        """Login or register user with Google OAuth"""
        try:
            # Verify Google ID token
            google_user = await self._verify_google_token(id_token_str)
            if not google_user:
                return {"error": "Invalid Google token"}

            # Check if user exists by Google ID
            user = await self.user_repo.get_by_google_id(google_user.google_id)
            
            if not user:
                # Check if user exists by email
                user = await self.user_repo.get_by_email(google_user.email)
                
                if user:
                    # Link Google account to existing user
                    await self.user_repo.update_by_id(
                        user["_id"], 
                        {"google_id": google_user.google_id}
                    )
                else:
                    # Create new user
                    user_create = UserCreate(
                        email=google_user.email,
                        name=google_user.name,
                        password="",  # No password for Google users
                        profile_image=google_user.picture
                    )
                    
                    user_id = await self.user_repo.create_user(user_create, "")
                    if not user_id:
                        return {"error": "Failed to create user"}
                    
                    # Update with Google ID and email verification
                    await self.user_repo.update_by_id(user_id, {
                        "google_id": google_user.google_id,
                        "email_verified": google_user.email_verified
                    })
                    
                    user = await self.user_repo.get_by_id(user_id)

            # Check if user is active
            if user.get("status") != "active":
                return {"error": "Account is not active"}

            # Generate tokens
            tokens = await self._generate_tokens(user)
            
            # Update login info
            await self.user_repo.update_login_info(user["_id"])

            return {
                "user": self._format_user_response(user),
                "tokens": tokens,
                "message": "Google login successful"
            }

        except Exception as e:
            logger.error(f"Error with Google login: {e}")
            return {"error": "Google login failed"}

    async def refresh_access_token(self, refresh_token: str) -> Optional[Dict[str, Any]]:
        """Refresh access token using refresh token"""
        try:
            # Verify refresh token
            payload = verify_token(refresh_token, "refresh")
            if not payload:
                return {"error": "Invalid refresh token"}

            # Check if token exists and is valid
            token_doc = await self.refresh_token_repo.get_by_token(refresh_token)
            if not token_doc or token_doc["revoked"]:
                return {"error": "Refresh token is revoked"}

            if token_doc["expires_at"] < datetime.utcnow():
                return {"error": "Refresh token has expired"}

            # Get user
            user = await self.user_repo.get_by_id(str(token_doc["user_id"]))
            if not user:
                return {"error": "User not found"}

            # Check if user is active
            if user.get("status") != "active":
                return {"error": "Account is not active"}

            # Generate new access token
            access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
            access_token = create_access_token(
                data={"sub": user["email"], "user_id": user["_id"], "role": user["role"]},
                expires_delta=access_token_expires
            )

            return {
                "access_token": access_token,
                "token_type": "bearer",
                "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
            }

        except Exception as e:
            logger.error(f"Error refreshing token: {e}")
            return {"error": "Token refresh failed"}

    async def logout_user(self, refresh_token: str = None, user_id: str = None) -> bool:
        """Logout user by revoking refresh tokens"""
        try:
            if refresh_token:
                return await self.refresh_token_repo.revoke_token(refresh_token)
            elif user_id:
                count = await self.refresh_token_repo.revoke_all_user_tokens(user_id)
                return count > 0
            return False
        except Exception as e:
            logger.error(f"Error logging out user: {e}")
            return False

    async def change_password(
        self, 
        user_id: str, 
        current_password: str, 
        new_password: str
    ) -> Optional[Dict[str, Any]]:
        """Change user password"""
        try:
            # Get user
            user = await self.user_repo.get_by_id(user_id)
            if not user:
                return {"error": "User not found"}

            # Verify current password (skip for Google users)
            if user.get("hashed_password") and not verify_password(current_password, user["hashed_password"]):
                return {"error": "Current password is incorrect"}

            # Hash new password
            hashed_password = get_password_hash(new_password)

            # Update password
            success = await self.user_repo.update_password(user_id, hashed_password)
            if not success:
                return {"error": "Failed to update password"}

            # Revoke all refresh tokens to force re-login
            await self.refresh_token_repo.revoke_all_user_tokens(user_id)

            return {"message": "Password changed successfully"}

        except Exception as e:
            logger.error(f"Error changing password: {e}")
            return {"error": "Password change failed"}

    async def request_password_reset(self, email: str) -> Optional[Dict[str, Any]]:
        """Request password reset"""
        try:
            # Check if user exists
            user = await self.user_repo.get_by_email(email)
            if not user:
                # Don't reveal if email exists or not
                return {"message": "If the email exists, a reset link has been sent"}

            # Generate reset token
            reset_token = generate_password_reset_token(email)

            # TODO: Send email with reset token
            # For now, return the token (in production, this should be sent via email)
            
            return {
                "message": "Password reset link has been sent to your email",
                "reset_token": reset_token  # Remove this in production
            }

        except Exception as e:
            logger.error(f"Error requesting password reset: {e}")
            return {"error": "Password reset request failed"}

    async def reset_password(self, token: str, new_password: str) -> Optional[Dict[str, Any]]:
        """Reset password using reset token"""
        try:
            # Verify reset token
            email = verify_password_reset_token(token)
            if not email:
                return {"error": "Invalid or expired reset token"}

            # Get user
            user = await self.user_repo.get_by_email(email)
            if not user:
                return {"error": "User not found"}

            # Hash new password
            hashed_password = get_password_hash(new_password)

            # Update password
            success = await self.user_repo.update_password(user["_id"], hashed_password)
            if not success:
                return {"error": "Failed to update password"}

            # Revoke all refresh tokens
            await self.refresh_token_repo.revoke_all_user_tokens(user["_id"])

            return {"message": "Password reset successfully"}

        except Exception as e:
            logger.error(f"Error resetting password: {e}")
            return {"error": "Password reset failed"}

    async def _generate_tokens(self, user: Dict[str, Any]) -> Token:
        """Generate access and refresh tokens for user"""
        # Create access token
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": user["email"], "user_id": user["_id"], "role": user["role"]},
            expires_delta=access_token_expires
        )

        # Create refresh token
        refresh_token = create_refresh_token(
            data={"sub": user["email"], "user_id": user["_id"]}
        )

        # Store refresh token in database
        await self.refresh_token_repo.create_refresh_token(
            refresh_token, 
            user["_id"], 
            settings.REFRESH_TOKEN_EXPIRE_DAYS
        )

        return Token(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )

    async def _verify_google_token(self, id_token_str: str) -> Optional[GoogleUserInfo]:
        """Verify Google ID token"""
        try:
            if not settings.GOOGLE_CLIENT_ID:
                logger.error("Google Client ID not configured")
                return None

            # Verify the token
            idinfo = id_token.verify_oauth2_token(
                id_token_str, 
                requests.Request(), 
                settings.GOOGLE_CLIENT_ID
            )

            return GoogleUserInfo(
                google_id=idinfo["sub"],
                email=idinfo["email"],
                name=idinfo["name"],
                picture=idinfo.get("picture"),
                email_verified=idinfo.get("email_verified", False)
            )

        except Exception as e:
            logger.error(f"Error verifying Google token: {e}")
            return None

    def _format_user_response(self, user: Dict[str, Any]) -> Dict[str, Any]:
        """Format user data for response"""
        return {
            "id": user["_id"],
            "email": user["email"],
            "name": user["name"],
            "phone": user.get("phone"),
            "school": user.get("school"),
            "class_level": user.get("class_level"),
            "location": user.get("location"),
            "bio": user.get("bio"),
            "profile_image": user.get("profile_image"),
            "role": user["role"],
            "status": user["status"],
            "email_verified": user["email_verified"],
            "phone_verified": user.get("phone_verified", False),
            "created_at": user["created_at"],
            "last_login": user.get("last_login")
        }

