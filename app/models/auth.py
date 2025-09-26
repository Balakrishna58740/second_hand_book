from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field
from bson import ObjectId
from app.models.user import PyObjectId, UserRole


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenData(BaseModel):
    user_id: Optional[str] = None
    email: Optional[str] = None
    role: Optional[UserRole] = None


class RefreshTokenInDB(BaseModel):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    token: str
    user_id: PyObjectId
    expires_at: datetime
    created_at: datetime = Field(default_factory=datetime.utcnow)
    revoked: bool = False
    revoked_at: Optional[datetime] = None

    class Config:
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=100)
    name: str = Field(..., min_length=2, max_length=100)
    phone: Optional[str] = Field(None, regex=r"^\+?[1-9]\d{1,14}$")
    school: Optional[str] = Field(None, max_length=200)
    class_level: Optional[str] = Field(None, max_length=50)
    location: Optional[str] = Field(None, max_length=200)


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordReset(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8, max_length=100)


class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=100)


class EmailVerificationRequest(BaseModel):
    email: EmailStr


class EmailVerification(BaseModel):
    token: str


class PhoneVerificationRequest(BaseModel):
    phone: str = Field(..., regex=r"^\+?[1-9]\d{1,14}$")


class PhoneVerification(BaseModel):
    phone: str = Field(..., regex=r"^\+?[1-9]\d{1,14}$")
    code: str = Field(..., min_length=4, max_length=6)


class GoogleAuthRequest(BaseModel):
    id_token: str


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: Optional[str] = None


class AuthResponse(BaseModel):
    user: dict
    tokens: Token
    message: str = "Authentication successful"

