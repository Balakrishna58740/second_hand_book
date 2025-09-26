from typing import Optional, List, Any, Generic, TypeVar
from pydantic import BaseModel, Field
from pydantic.generics import GenericModel

T = TypeVar('T')


class ResponseModel(GenericModel, Generic[T]):
    success: bool = True
    message: str = "Operation successful"
    data: Optional[T] = None
    errors: Optional[List[str]] = None


class ErrorResponse(BaseModel):
    success: bool = False
    message: str
    errors: Optional[List[str]] = None
    error_code: Optional[str] = None


class PaginationParams(BaseModel):
    page: int = Field(1, ge=1, description="Page number")
    size: int = Field(20, ge=1, le=100, description="Items per page")
    sort_by: Optional[str] = Field(None, description="Field to sort by")
    sort_order: Optional[str] = Field("desc", regex="^(asc|desc)$", description="Sort order")


class PaginatedResponse(GenericModel, Generic[T]):
    success: bool = True
    message: str = "Data retrieved successfully"
    data: List[T]
    pagination: dict
    total: int
    page: int
    size: int
    pages: int


class SuccessResponse(BaseModel):
    success: bool = True
    message: str = "Operation completed successfully"


class FileUploadResponse(BaseModel):
    success: bool = True
    message: str = "File uploaded successfully"
    url: str
    public_id: Optional[str] = None
    file_size: Optional[int] = None
    file_type: Optional[str] = None


class HealthCheckResponse(BaseModel):
    status: str = "healthy"
    version: str
    timestamp: str
    database: str = "connected"
    uptime: Optional[str] = None


class SearchParams(BaseModel):
    query: Optional[str] = Field(None, description="Search query")
    filters: Optional[dict] = Field(None, description="Additional filters")
    page: int = Field(1, ge=1, description="Page number")
    size: int = Field(20, ge=1, le=100, description="Items per page")
    sort_by: Optional[str] = Field(None, description="Field to sort by")
    sort_order: Optional[str] = Field("desc", regex="^(asc|desc)$", description="Sort order")


class BulkOperationRequest(BaseModel):
    ids: List[str] = Field(..., min_items=1, max_items=100)
    action: str = Field(..., description="Action to perform")
    data: Optional[dict] = Field(None, description="Additional data for the action")


class BulkOperationResponse(BaseModel):
    success: bool = True
    message: str = "Bulk operation completed"
    processed: int
    successful: int
    failed: int
    errors: Optional[List[dict]] = None


class StatsResponse(BaseModel):
    success: bool = True
    message: str = "Statistics retrieved successfully"
    data: dict
    generated_at: str

