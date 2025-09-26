from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from bson import ObjectId
from enum import Enum
from app.models.user import PyObjectId


class MessageType(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    SYSTEM = "system"


class MessageStatus(str, Enum):
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"


class ChatStatus(str, Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"
    BLOCKED = "blocked"


class MessageBase(BaseModel):
    content: str = Field(..., max_length=1000)
    message_type: MessageType = MessageType.TEXT
    image_url: Optional[str] = None


class MessageCreate(MessageBase):
    pass


class MessageInDB(MessageBase):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    chat_id: PyObjectId
    sender_id: PyObjectId
    status: MessageStatus = MessageStatus.SENT
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    read_at: Optional[datetime] = None
    edited: bool = False
    edited_at: Optional[datetime] = None

    class Config:
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


class Message(MessageBase):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    chat_id: PyObjectId
    sender_id: PyObjectId
    status: MessageStatus
    created_at: datetime
    updated_at: datetime
    read_at: Optional[datetime] = None
    edited: bool = False
    edited_at: Optional[datetime] = None

    class Config:
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


class MessageWithSender(Message):
    sender_name: str
    sender_image: Optional[str] = None


class ChatBase(BaseModel):
    book_id: PyObjectId
    buyer_id: PyObjectId
    seller_id: PyObjectId


class ChatCreate(ChatBase):
    initial_message: Optional[str] = Field(None, max_length=1000)


class ChatInDB(ChatBase):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    status: ChatStatus = ChatStatus.ACTIVE
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_message_at: Optional[datetime] = None
    last_message: Optional[str] = None
    unread_count_buyer: int = 0
    unread_count_seller: int = 0
    archived_by_buyer: bool = False
    archived_by_seller: bool = False
    blocked_by_buyer: bool = False
    blocked_by_seller: bool = False

    class Config:
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


class Chat(ChatBase):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    status: ChatStatus
    created_at: datetime
    updated_at: datetime
    last_message_at: Optional[datetime] = None
    last_message: Optional[str] = None
    unread_count_buyer: int = 0
    unread_count_seller: int = 0

    class Config:
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}


class ChatWithDetails(Chat):
    book_title: str
    book_image: Optional[str] = None
    book_price: float
    buyer_name: str
    buyer_image: Optional[str] = None
    seller_name: str
    seller_image: Optional[str] = None
    messages: List[MessageWithSender] = []


class ChatList(BaseModel):
    id: str
    book_id: str
    book_title: str
    book_image: Optional[str] = None
    book_price: float
    other_user_id: str
    other_user_name: str
    other_user_image: Optional[str] = None
    last_message: Optional[str] = None
    last_message_at: Optional[datetime] = None
    unread_count: int = 0
    status: ChatStatus
    created_at: datetime


class ChatUpdate(BaseModel):
    status: Optional[ChatStatus] = None
    archived_by_buyer: Optional[bool] = None
    archived_by_seller: Optional[bool] = None
    blocked_by_buyer: Optional[bool] = None
    blocked_by_seller: Optional[bool] = None

