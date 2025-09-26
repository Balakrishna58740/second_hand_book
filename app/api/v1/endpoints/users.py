from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from typing import Optional

from app.models.user import UserUpdate, UserProfile
from app.schemas.common import ResponseModel, SuccessResponse, PaginationParams, PaginatedResponse
from app.repositories.user import UserRepository
from app.api.v1.dependencies.auth import get_current_user, get_current_admin_user, require_user_access
from app.db.database import get_database

router = APIRouter()


async def get_user_repository() -> UserRepository:
    """Get user repository instance"""
    database = await get_database()
    return UserRepository(database)


@router.get("/profile", response_model=ResponseModel[UserProfile])
async def get_user_profile(
    current_user: dict = Depends(get_current_user)
):
    """Get current user profile"""
    profile = UserProfile(
        id=current_user["_id"],
        email=current_user["email"],
        name=current_user["name"],
        phone=current_user.get("phone"),
        school=current_user.get("school"),
        class_level=current_user.get("class_level"),
        location=current_user.get("location"),
        bio=current_user.get("bio"),
        profile_image=current_user.get("profile_image"),
        role=current_user["role"],
        status=current_user["status"],
        email_verified=current_user["email_verified"],
        phone_verified=current_user.get("phone_verified", False),
        created_at=current_user["created_at"],
        last_login=current_user.get("last_login")
    )
    
    return ResponseModel(
        success=True,
        message="Profile retrieved successfully",
        data=profile
    )


@router.put("/profile", response_model=ResponseModel[UserProfile])
async def update_user_profile(
    user_data: UserUpdate,
    current_user: dict = Depends(get_current_user),
    user_repo: UserRepository = Depends(get_user_repository)
):
    """Update current user profile"""
    success = await user_repo.update_user(current_user["_id"], user_data)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to update profile"
        )
    
    # Get updated user
    updated_user = await user_repo.get_by_id(current_user["_id"])
    if not updated_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    profile = UserProfile(
        id=updated_user["_id"],
        email=updated_user["email"],
        name=updated_user["name"],
        phone=updated_user.get("phone"),
        school=updated_user.get("school"),
        class_level=updated_user.get("class_level"),
        location=updated_user.get("location"),
        bio=updated_user.get("bio"),
        profile_image=updated_user.get("profile_image"),
        role=updated_user["role"],
        status=updated_user["status"],
        email_verified=updated_user["email_verified"],
        phone_verified=updated_user.get("phone_verified", False),
        created_at=updated_user["created_at"],
        last_login=updated_user.get("last_login")
    )
    
    return ResponseModel(
        success=True,
        message="Profile updated successfully",
        data=profile
    )


@router.get("/{user_id}", response_model=ResponseModel[UserProfile])
async def get_user_by_id(
    user_id: str,
    current_user: dict = Depends(get_current_user),
    user_repo: UserRepository = Depends(get_user_repository)
):
    """Get user by ID (public profile)"""
    user = await user_repo.get_by_id(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Return limited public profile information
    profile = UserProfile(
        id=user["_id"],
        email=user["email"] if current_user["role"] == "admin" else "",
        name=user["name"],
        phone=user.get("phone") if current_user["_id"] == user_id or current_user["role"] == "admin" else None,
        school=user.get("school"),
        class_level=user.get("class_level"),
        location=user.get("location"),
        bio=user.get("bio"),
        profile_image=user.get("profile_image"),
        role=user["role"],
        status=user["status"],
        email_verified=user["email_verified"] if current_user["role"] == "admin" else False,
        phone_verified=user.get("phone_verified", False) if current_user["role"] == "admin" else False,
        created_at=user["created_at"],
        last_login=user.get("last_login") if current_user["role"] == "admin" else None
    )
    
    return ResponseModel(
        success=True,
        message="User profile retrieved successfully",
        data=profile
    )


@router.post("/upload-avatar", response_model=ResponseModel[dict])
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
    user_repo: UserRepository = Depends(get_user_repository)
):
    """Upload user avatar image"""
    # Validate file type
    if not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be an image"
        )
    
    # Validate file size (5MB limit)
    if file.size > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size must be less than 5MB"
        )
    
    # TODO: Implement file upload to cloud storage (Cloudinary)
    # For now, return a placeholder URL
    image_url = f"https://placeholder.com/avatar_{current_user['_id']}.jpg"
    
    # Update user profile image
    success = await user_repo.update_by_id(
        current_user["_id"], 
        {"profile_image": image_url}
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to update profile image"
        )
    
    return ResponseModel(
        success=True,
        message="Avatar uploaded successfully",
        data={"image_url": image_url}
    )


@router.post("/verify-email", response_model=SuccessResponse)
async def verify_email(
    current_user: dict = Depends(get_current_user),
    user_repo: UserRepository = Depends(get_user_repository)
):
    """Verify user email (placeholder implementation)"""
    # TODO: Implement email verification logic
    success = await user_repo.verify_email(current_user["_id"])
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to verify email"
        )
    
    return SuccessResponse(message="Email verified successfully")


@router.post("/verify-phone", response_model=SuccessResponse)
async def verify_phone(
    current_user: dict = Depends(get_current_user),
    user_repo: UserRepository = Depends(get_user_repository)
):
    """Verify user phone (placeholder implementation)"""
    # TODO: Implement phone verification logic
    success = await user_repo.verify_phone(current_user["_id"])
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to verify phone"
        )
    
    return SuccessResponse(message="Phone verified successfully")


# Admin-only endpoints
@router.get("/", response_model=PaginatedResponse[UserProfile])
async def list_users(
    pagination: PaginationParams = Depends(),
    query: Optional[str] = None,
    role: Optional[str] = None,
    status: Optional[str] = None,
    school: Optional[str] = None,
    current_user: dict = Depends(get_current_admin_user),
    user_repo: UserRepository = Depends(get_user_repository)
):
    """List all users (admin only)"""
    skip = (pagination.page - 1) * pagination.size
    
    users = await user_repo.search_users(
        query=query,
        role=role,
        status=status,
        school=school,
        skip=skip,
        limit=pagination.size
    )
    
    total = await user_repo.count({})
    pages = (total + pagination.size - 1) // pagination.size
    
    user_profiles = []
    for user in users:
        profile = UserProfile(
            id=user["_id"],
            email=user["email"],
            name=user["name"],
            phone=user.get("phone"),
            school=user.get("school"),
            class_level=user.get("class_level"),
            location=user.get("location"),
            bio=user.get("bio"),
            profile_image=user.get("profile_image"),
            role=user["role"],
            status=user["status"],
            email_verified=user["email_verified"],
            phone_verified=user.get("phone_verified", False),
            created_at=user["created_at"],
            last_login=user.get("last_login")
        )
        user_profiles.append(profile)
    
    return PaginatedResponse(
        success=True,
        message="Users retrieved successfully",
        data=user_profiles,
        pagination={
            "page": pagination.page,
            "size": pagination.size,
            "total": total,
            "pages": pages
        },
        total=total,
        page=pagination.page,
        size=pagination.size,
        pages=pages
    )


@router.put("/{user_id}/status", response_model=SuccessResponse)
async def update_user_status(
    user_id: str,
    status: str,
    current_user: dict = Depends(get_current_admin_user),
    user_repo: UserRepository = Depends(get_user_repository)
):
    """Update user status (admin only)"""
    if status not in ["active", "inactive", "blocked"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid status"
        )
    
    success = await user_repo.update_status(user_id, status)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to update user status"
        )
    
    return SuccessResponse(message="User status updated successfully")


@router.put("/{user_id}/role", response_model=SuccessResponse)
async def update_user_role(
    user_id: str,
    role: str,
    current_user: dict = Depends(get_current_admin_user),
    user_repo: UserRepository = Depends(get_user_repository)
):
    """Update user role (admin only)"""
    if role not in ["student", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid role"
        )
    
    success = await user_repo.update_role(user_id, role)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to update user role"
        )
    
    return SuccessResponse(message="User role updated successfully")


@router.get("/stats/overview", response_model=ResponseModel[dict])
async def get_user_stats(
    current_user: dict = Depends(get_current_admin_user),
    user_repo: UserRepository = Depends(get_user_repository)
):
    """Get user statistics (admin only)"""
    stats = await user_repo.get_user_stats()
    
    return ResponseModel(
        success=True,
        message="User statistics retrieved successfully",
        data=stats
    )

