from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, validator
from bson import ObjectId
from enum import Enum
from app.models.user import PyObjectId


class BookCondition(str, Enum):
    NEW = "new"
    LIKE_NEW = "like_new"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"


class BookStatus(str, Enum):
    AVAILABLE = "available"
    SOLD = "sold"
    PENDING = "pending"
    REMOVED = "removed"
    UNDER_REVIEW = "under_review"


class BookCategory(str, Enum):
    TEXTBOOK = "textbook"
    REFERENCE = "reference"
    NOVEL = "novel"
    WORKBOOK = "workbook"
    GUIDE = "guide"
    OTHER = "other"


class BookImage(BaseModel):
    url: str
    public_id: Optional[str] = None  # For Cloudinary
    is_primary: bool = False


class BookBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    author: str = Field(..., min_length=1, max_length=100)
    isbn: Optional[str] = Field(None, regex=r"^(?:ISBN(?:-1[03])?:? )?(?=[0-9X]{10}$|(?=(?:[0-9]+[- ]){3})[- 0-9X]{13}$|97[89][0-9]{10}$|(?=(?:[0-9]+[- ]){4})[- 0-9]{17}$)(?:97[89][- ]?)?[0-9]{1,5}[- ]?[0-9]+[- ]?[0-9]+[- ]?[0-9X]$")
    class_level: str = Field(..., max_length=50)
    subject: str = Field(..., max_length=100)
    publication: str = Field(..., max_length=100)
    edition: Optional[str] = Field(None, max_length=50)
    publication_year: Optional[int] = Field(None, ge=1900, le=2030)
    category: BookCategory = BookCategory.TEXTBOOK
    condition: BookCondition
    price: float = Field(..., gt=0, le=10000)
    original_price: Optional[float] = Field(None, gt=0, le=10000)
    description: Optional[str] = Field(None, max_length=1000)
    location: str = Field(..., max_length=200)
    images: List[BookImage] = Field(default_factory=list, max_items=5)
    tags: List[str] = Field(default_factory=list, max_items=10)
    
    @validator('tags')
    def validate_tags(cls, v):
        return [tag.strip().lower() for tag in v if tag.strip()]


class BookCreate(BookBase):
    pass


class BookUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    author: Optional[str] = Field(None, min_length=1, max_length=100)
    isbn: Optional[str] = Field(None, regex=r"^(?:ISBN(?:-1[03])?:? )?(?=[0-9X]{10}$|(?=(?:[0-9]+[- ]){3})[- 0-9X]{13}$|97[89][0-9]{10}$|(?=(?:[0-9]+[- ]){4})[- 0-9]{17}$)(?:97[89][- ]?)?[0-9]{1,5}[- ]?[0-9]+[- ]?[0-9]+[- ]?[0-9X]$")
    class_level: Optional[str] = Field(None, max_length=50)
    subject: Optional[str] = Field(None, max_length=100)
    publication: Optional[str] = Field(None, max_length=100)
    edition: Optional[str] = Field(None, max_length=50)
    publication_year: Optional[int] = Field(None, ge=1900, le=2030)
    category: Optional[BookCategory] = None
    condition: Optional[BookCondition] = None
    price: Optional[float] = Field(None, gt=0, le=10000)
    original_price: Optional[float] = Field(None, gt=0, le=10000)
    description: Optional[str] = Field(None, max_length=1000)
    location: Optional[str] = Field(None, max_length=200)
    images: Optional[List[BookImage]] = Field(None, max_items=5)
    tags: Optional[List[str]] = Field(None, max_items=10)
    status: Optional[BookStatus] = None
    
    @validator('tags')
    def validate_tags(cls, v):
        if v is not None:
            return [tag.strip().lower() for tag in v if tag.strip()]
        return v


class BookInDB(BookBase):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    seller_id: PyObjectId
    status: BookStatus = BookStatus.UNDER_REVIEW
    views: int = 0
    favorites: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    sold_at: Optional[datetime] = None
    buyer_id: Optional[PyObjectId] = None
    admin_notes: Optional[str] = None

    class Config:
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


class Book(BookBase):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    seller_id: PyObjectId
    status: BookStatus
    views: int = 0
    favorites: int = 0
    created_at: datetime
    updated_at: datetime
    sold_at: Optional[datetime] = None
    buyer_id: Optional[PyObjectId] = None

    class Config:
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


class BookWithSeller(Book):
    seller_name: str
    seller_phone: Optional[str]
    seller_email: str
    seller_location: Optional[str]


class BookSearchFilters(BaseModel):
    query: Optional[str] = None
    class_level: Optional[str] = None
    subject: Optional[str] = None
    publication: Optional[str] = None
    condition: Optional[List[BookCondition]] = None
    category: Optional[List[BookCategory]] = None
    min_price: Optional[float] = Field(None, ge=0)
    max_price: Optional[float] = Field(None, ge=0)
    location: Optional[str] = None
    tags: Optional[List[str]] = None
    seller_id: Optional[str] = None


class BookStats(BaseModel):
    total_books: int
    available_books: int
    sold_books: int
    pending_books: int
    under_review_books: int
    average_price: float
    books_by_condition: dict
    books_by_category: dict
    books_by_class: dict

