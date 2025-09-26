from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field
from bson import ObjectId
from enum import Enum


class UserRole(str, Enum):
    STUDENT = "student"
    ADMIN = "admin"


class UserStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    BLOCKED = "blocked"


class PyObjectId(ObjectId):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid objectid")
        return ObjectId(v)

    @classmethod
    def __modify_schema__(cls, field_schema):
        field_schema.update(type="string")


class UserBase(BaseModel):
    email: EmailStr
    name: str = Field(..., min_length=2, max_length=100)
    phone: Optional[str] = Field(None, regex=r"^\+?[1-9]\d{1,14}$")
    school: Optional[str] = Field(None, max_length=200)
    class_level: Optional[str] = Field(None, max_length=50)
    location: Optional[str] = Field(None, max_length=200)
    bio: Optional[str] = Field(None, max_length=500)
    profile_image: Optional[str] = None
    role: UserRole = UserRole.STUDENT
    status: UserStatus = UserStatus.ACTIVE


class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=100)


class UserUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    phone: Optional[str] = Field(None, regex=r"^\+?[1-9]\d{1,14}$")
    school: Optional[str] = Field(None, max_length=200)
    class_level: Optional[str] = Field(None, max_length=50)
    location: Optional[str] = Field(None, max_length=200)
    bio: Optional[str] = Field(None, max_length=500)
    profile_image: Optional[str] = None


class UserInDB(UserBase):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    hashed_password: str
    google_id: Optional[str] = None
    email_verified: bool = False
    phone_verified: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_login: Optional[datetime] = None
    login_count: int = 0

    class Config:
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


class User(UserBase):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    email_verified: bool = False
    phone_verified: bool = False
    created_at: datetime
    updated_at: datetime
    last_login: Optional[datetime] = None
    login_count: int = 0

    class Config:
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


class UserProfile(BaseModel):
    id: str
    email: EmailStr
    name: str
    phone: Optional[str]
    school: Optional[str]
    class_level: Optional[str]
    location: Optional[str]
    bio: Optional[str]
    profile_image: Optional[str]
    role: UserRole
    status: UserStatus
    email_verified: bool
    phone_verified: bool
    created_at: datetime
    last_login: Optional[datetime]


class GoogleUserInfo(BaseModel):
    google_id: str
    email: EmailStr
    name: str
    picture: Optional[str] = None
    email_verified: bool = False

