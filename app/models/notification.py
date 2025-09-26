from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from bson import ObjectId
from enum import Enum
from app.models.user import PyObjectId


class NotificationType(str, Enum):
    BOOK_MATCH = "book_match"
    NEW_MESSAGE = "new_message"
    BOOK_SOLD = "book_sold"
    BOOK_APPROVED = "book_approved"
    BOOK_REJECTED = "book_rejected"
    INTEREST_SHOWN = "interest_shown"
    PRICE_DROP = "price_drop"
    SYSTEM_ANNOUNCEMENT = "system_announcement"
    ACCOUNT_UPDATE = "account_update"


class NotificationPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class NotificationBase(BaseModel):
    title: str = Field(..., max_length=200)
    message: str = Field(..., max_length=500)
    notification_type: NotificationType
    priority: NotificationPriority = NotificationPriority.MEDIUM
    data: Optional[Dict[str, Any]] = Field(default_factory=dict)
    action_url: Optional[str] = None
    image_url: Optional[str] = None


class NotificationCreate(NotificationBase):
    user_id: PyObjectId


class NotificationInDB(NotificationBase):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    user_id: PyObjectId
    read: bool = False
    read_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None
    sent_via_email: bool = False
    sent_via_push: bool = False

    class Config:
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


class Notification(NotificationBase):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    user_id: PyObjectId
    read: bool = False
    read_at: Optional[datetime] = None
    created_at: datetime
    expires_at: Optional[datetime] = None

    class Config:
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


class NotificationUpdate(BaseModel):
    read: Optional[bool] = None


class NotificationStats(BaseModel):
    total_notifications: int
    unread_notifications: int
    notifications_by_type: Dict[str, int]
    notifications_by_priority: Dict[str, int]


class BulkNotificationCreate(BaseModel):
    user_ids: list[PyObjectId]
    title: str = Field(..., max_length=200)
    message: str = Field(..., max_length=500)
    notification_type: NotificationType
    priority: NotificationPriority = NotificationPriority.MEDIUM
    data: Optional[Dict[str, Any]] = Field(default_factory=dict)
    action_url: Optional[str] = None
    image_url: Optional[str] = None
    expires_at: Optional[datetime] = None


class NotificationPreferences(BaseModel):
    user_id: PyObjectId
    email_notifications: bool = True
    push_notifications: bool = True
    book_match_notifications: bool = True
    message_notifications: bool = True
    price_drop_notifications: bool = True
    system_notifications: bool = True
    marketing_notifications: bool = False

    class Config:
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


class NotificationPreferencesUpdate(BaseModel):
    email_notifications: Optional[bool] = None
    push_notifications: Optional[bool] = None
    book_match_notifications: Optional[bool] = None
    message_notifications: Optional[bool] = None
    price_drop_notifications: Optional[bool] = None
    system_notifications: Optional[bool] = None
    marketing_notifications: Optional[bool] = None

