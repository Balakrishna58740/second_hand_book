from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from typing import Optional, List

from app.models.book import BookCreate, BookUpdate, BookSearchFilters, BookCondition, BookCategory
from app.schemas.common import ResponseModel, SuccessResponse, PaginationParams, PaginatedResponse
from app.services.book import BookService
from app.repositories.book import BookRepository
from app.repositories.user import UserRepository
from app.api.v1.dependencies.auth import get_current_user, get_current_admin_user, get_optional_current_user
from app.db.database import get_database

router = APIRouter()


async def get_book_service() -> BookService:
    """Get book service instance"""
    database = await get_database()
    book_repo = BookRepository(database)
    user_repo = UserRepository(database)
    return BookService(book_repo, user_repo)


@router.post("/", response_model=ResponseModel[dict])
async def create_book(
    book_data: BookCreate,
    current_user: dict = Depends(get_current_user),
    book_service: BookService = Depends(get_book_service)
):
    """Create a new book listing"""
    result = await book_service.create_book(book_data, current_user["_id"])
    
    if "error" in result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["error"]
        )
    
    return ResponseModel(
        success=True,
        message=result["message"],
        data=result["book"]
    )


@router.get("/search", response_model=ResponseModel[dict])
async def search_books(
    query: Optional[str] = Query(None, description="Search query"),
    class_level: Optional[str] = Query(None, description="Class level"),
    subject: Optional[str] = Query(None, description="Subject"),
    publication: Optional[str] = Query(None, description="Publication"),
    condition: Optional[List[BookCondition]] = Query(None, description="Book conditions"),
    category: Optional[List[BookCategory]] = Query(None, description="Book categories"),
    min_price: Optional[float] = Query(None, ge=0, description="Minimum price"),
    max_price: Optional[float] = Query(None, ge=0, description="Maximum price"),
    location: Optional[str] = Query(None, description="Location"),
    tags: Optional[List[str]] = Query(None, description="Tags"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Items per page"),
    sort_by: Optional[str] = Query("created_at", description="Sort field"),
    sort_order: Optional[str] = Query("desc", regex="^(asc|desc)$", description="Sort order"),
    current_user: Optional[dict] = Depends(get_optional_current_user),
    book_service: BookService = Depends(get_book_service)
):
    """Search books with filters"""
    filters = BookSearchFilters(
        query=query,
        class_level=class_level,
        subject=subject,
        publication=publication,
        condition=condition,
        category=category,
        min_price=min_price,
        max_price=max_price,
        location=location,
        tags=tags
    )
    
    result = await book_service.search_books(filters, page, size, sort_by, sort_order)
    
    if "error" in result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["error"]
        )
    
    return ResponseModel(
        success=True,
        message=result["message"],
        data={
            "books": result["books"],
            "pagination": result["pagination"]
        }
    )


@router.get("/my-books", response_model=ResponseModel[dict])
async def get_my_books(
    status: Optional[str] = Query(None, description="Book status filter"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: dict = Depends(get_current_user),
    book_service: BookService = Depends(get_book_service)
):
    """Get current user's books"""
    result = await book_service.get_user_books(current_user["_id"], status, page, size)
    
    if "error" in result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["error"]
        )
    
    return ResponseModel(
        success=True,
        message=result["message"],
        data={
            "books": result["books"],
            "pagination": result["pagination"]
        }
    )


@router.get("/recent", response_model=ResponseModel[List[dict]])
async def get_recent_books(
    days: int = Query(7, ge=1, le=30, description="Number of days"),
    limit: int = Query(10, ge=1, le=50, description="Number of books"),
    book_service: BookService = Depends(get_book_service)
):
    """Get recently added books"""
    books = await book_service.get_recent_books(days, limit)
    
    return ResponseModel(
        success=True,
        message="Recent books retrieved successfully",
        data=books
    )


@router.get("/popular", response_model=ResponseModel[List[dict]])
async def get_popular_books(
    limit: int = Query(10, ge=1, le=50, description="Number of books"),
    book_service: BookService = Depends(get_book_service)
):
    """Get popular books based on views"""
    books = await book_service.get_popular_books(limit)
    
    return ResponseModel(
        success=True,
        message="Popular books retrieved successfully",
        data=books
    )


@router.get("/stats", response_model=ResponseModel[dict])
async def get_book_stats(
    current_user: dict = Depends(get_current_admin_user),
    book_service: BookService = Depends(get_book_service)
):
    """Get book statistics (admin only)"""
    stats = await book_service.get_book_stats()
    
    return ResponseModel(
        success=True,
        message="Book statistics retrieved successfully",
        data=stats
    )


@router.get("/{book_id}", response_model=ResponseModel[dict])
async def get_book(
    book_id: str,
    current_user: Optional[dict] = Depends(get_optional_current_user),
    book_service: BookService = Depends(get_book_service)
):
    """Get book by ID"""
    user_id = current_user["_id"] if current_user else None
    result = await book_service.get_book(book_id, user_id)
    
    if "error" in result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=result["error"]
        )
    
    return ResponseModel(
        success=True,
        message=result["message"],
        data=result["book"]
    )


@router.put("/{book_id}", response_model=ResponseModel[dict])
async def update_book(
    book_id: str,
    book_data: BookUpdate,
    current_user: dict = Depends(get_current_user),
    book_service: BookService = Depends(get_book_service)
):
    """Update book listing"""
    result = await book_service.update_book(book_id, book_data, current_user["_id"])
    
    if "error" in result:
        if "not found" in result["error"].lower():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=result["error"]
            )
        elif "not authorized" in result["error"].lower():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=result["error"]
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result["error"]
            )
    
    return ResponseModel(
        success=True,
        message=result["message"],
        data=result["book"]
    )


@router.delete("/{book_id}", response_model=SuccessResponse)
async def delete_book(
    book_id: str,
    current_user: dict = Depends(get_current_user),
    book_service: BookService = Depends(get_book_service)
):
    """Delete book listing"""
    result = await book_service.delete_book(book_id, current_user["_id"])
    
    if "error" in result:
        if "not found" in result["error"].lower():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=result["error"]
            )
        elif "not authorized" in result["error"].lower():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=result["error"]
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result["error"]
            )
    
    return SuccessResponse(message=result["message"])


@router.post("/{book_id}/mark-sold", response_model=SuccessResponse)
async def mark_book_sold(
    book_id: str,
    buyer_id: str,
    current_user: dict = Depends(get_current_user),
    book_service: BookService = Depends(get_book_service)
):
    """Mark book as sold"""
    result = await book_service.mark_book_sold(book_id, current_user["_id"], buyer_id)
    
    if "error" in result:
        if "not found" in result["error"].lower():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=result["error"]
            )
        elif "not authorized" in result["error"].lower():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=result["error"]
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result["error"]
            )
    
    return SuccessResponse(message=result["message"])


@router.get("/{book_id}/similar", response_model=ResponseModel[List[dict]])
async def get_similar_books(
    book_id: str,
    limit: int = Query(5, ge=1, le=20, description="Number of similar books"),
    book_service: BookService = Depends(get_book_service)
):
    """Get similar books"""
    books = await book_service.get_similar_books(book_id, limit)
    
    return ResponseModel(
        success=True,
        message="Similar books retrieved successfully",
        data=books
    )


@router.post("/{book_id}/upload-images", response_model=ResponseModel[dict])
async def upload_book_images(
    book_id: str,
    files: List[UploadFile] = File(...),
    current_user: dict = Depends(get_current_user),
    book_service: BookService = Depends(get_book_service)
):
    """Upload images for a book"""
    # Validate file count
    if len(files) > 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum 5 images allowed"
        )
    
    # Validate file types and sizes
    for file in files:
        if not file.content_type.startswith("image/"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File {file.filename} must be an image"
            )
        
        if file.size > 5 * 1024 * 1024:  # 5MB limit
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File {file.filename} size must be less than 5MB"
            )
    
    # TODO: Implement file upload to cloud storage (Cloudinary)
    # For now, return placeholder URLs
    image_urls = []
    for i, file in enumerate(files):
        image_url = f"https://placeholder.com/book_{book_id}_image_{i}.jpg"
        image_urls.append({
            "url": image_url,
            "is_primary": i == 0
        })
    
    # TODO: Update book with image URLs
    
    return ResponseModel(
        success=True,
        message="Images uploaded successfully",
        data={"images": image_urls}
    )


# Admin endpoints
@router.put("/{book_id}/approve", response_model=SuccessResponse)
async def approve_book(
    book_id: str,
    admin_notes: Optional[str] = None,
    current_user: dict = Depends(get_current_admin_user),
    book_service: BookService = Depends(get_book_service)
):
    """Approve book listing (admin only)"""
    result = await book_service.approve_book(book_id, admin_notes)
    
    if "error" in result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["error"]
        )
    
    return SuccessResponse(message=result["message"])


@router.put("/{book_id}/reject", response_model=SuccessResponse)
async def reject_book(
    book_id: str,
    admin_notes: Optional[str] = None,
    current_user: dict = Depends(get_current_admin_user),
    book_service: BookService = Depends(get_book_service)
):
    """Reject book listing (admin only)"""
    result = await book_service.reject_book(book_id, admin_notes)
    
    if "error" in result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["error"]
        )
    
    return SuccessResponse(message=result["message"])


@router.get("/user/{user_id}", response_model=ResponseModel[dict])
async def get_user_books(
    user_id: str,
    status: Optional[str] = Query(None, description="Book status filter"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: dict = Depends(get_current_user),
    book_service: BookService = Depends(get_book_service)
):
    """Get books by user ID"""
    # Only allow users to see their own books or admin to see any user's books
    if current_user["_id"] != user_id and current_user["role"] != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view these books"
        )
    
    result = await book_service.get_user_books(user_id, status, page, size)
    
    if "error" in result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["error"]
        )
    
    return ResponseModel(
        success=True,
        message=result["message"],
        data={
            "books": result["books"],
            "pagination": result["pagination"]
        }
    )

