from typing import Optional, List, Dict, Any
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
from datetime import datetime
import logging

from app.repositories.base import BaseRepository
from app.models.user import UserInDB, UserCreate, UserUpdate

logger = logging.getLogger(__name__)


class UserRepository(BaseRepository[UserInDB]):
    def __init__(self, database: AsyncIOMotorDatabase):
        super().__init__(database, "users")

    async def create_user(self, user_data: UserCreate, hashed_password: str) -> Optional[str]:
        """Create a new user"""
        try:
            user_dict = user_data.dict()
            user_dict["hashed_password"] = hashed_password
            user_dict["email_verified"] = False
            user_dict["phone_verified"] = False
            user_dict["login_count"] = 0
            
            return await self.create(user_dict)
        except Exception as e:
            logger.error(f"Error creating user: {e}")
            return None

    async def get_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Get user by email"""
        return await self.get_by_field("email", email)

    async def get_by_phone(self, phone: str) -> Optional[Dict[str, Any]]:
        """Get user by phone"""
        return await self.get_by_field("phone", phone)

    async def get_by_google_id(self, google_id: str) -> Optional[Dict[str, Any]]:
        """Get user by Google ID"""
        return await self.get_by_field("google_id", google_id)

    async def update_user(self, user_id: str, user_data: UserUpdate) -> bool:
        """Update user information"""
        try:
            update_dict = {k: v for k, v in user_data.dict().items() if v is not None}
            if not update_dict:
                return True
            
            return await self.update_by_id(user_id, update_dict)
        except Exception as e:
            logger.error(f"Error updating user: {e}")
            return False

    async def update_password(self, user_id: str, hashed_password: str) -> bool:
        """Update user password"""
        return await self.update_by_id(user_id, {"hashed_password": hashed_password})

    async def verify_email(self, user_id: str) -> bool:
        """Mark user email as verified"""
        return await self.update_by_id(user_id, {"email_verified": True})

    async def verify_phone(self, user_id: str) -> bool:
        """Mark user phone as verified"""
        return await self.update_by_id(user_id, {"phone_verified": True})

    async def update_login_info(self, user_id: str) -> bool:
        """Update user login information"""
        try:
            if not ObjectId.is_valid(user_id):
                return False
            
            result = await self.collection.update_one(
                {"_id": ObjectId(user_id)},
                {
                    "$set": {
                        "last_login": datetime.utcnow(),
                        "updated_at": datetime.utcnow()
                    },
                    "$inc": {"login_count": 1}
                }
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Error updating login info: {e}")
            return False

    async def update_status(self, user_id: str, status: str) -> bool:
        """Update user status"""
        return await self.update_by_id(user_id, {"status": status})

    async def update_role(self, user_id: str, role: str) -> bool:
        """Update user role"""
        return await self.update_by_id(user_id, {"role": role})

    async def search_users(
        self,
        query: str = None,
        role: str = None,
        status: str = None,
        school: str = None,
        skip: int = 0,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """Search users with filters"""
        try:
            filter_dict = {}
            
            if query:
                filter_dict["$or"] = [
                    {"name": {"$regex": query, "$options": "i"}},
                    {"email": {"$regex": query, "$options": "i"}},
                    {"school": {"$regex": query, "$options": "i"}}
                ]
            
            if role:
                filter_dict["role"] = role
            
            if status:
                filter_dict["status"] = status
            
            if school:
                filter_dict["school"] = {"$regex": school, "$options": "i"}
            
            return await self.get_many(filter_dict, skip, limit)
        except Exception as e:
            logger.error(f"Error searching users: {e}")
            return []

    async def get_user_stats(self) -> Dict[str, Any]:
        """Get user statistics"""
        try:
            pipeline = [
                {
                    "$group": {
                        "_id": None,
                        "total_users": {"$sum": 1},
                        "active_users": {
                            "$sum": {"$cond": [{"$eq": ["$status", "active"]}, 1, 0]}
                        },
                        "verified_users": {
                            "$sum": {"$cond": ["$email_verified", 1, 0]}
                        },
                        "students": {
                            "$sum": {"$cond": [{"$eq": ["$role", "student"]}, 1, 0]}
                        },
                        "admins": {
                            "$sum": {"$cond": [{"$eq": ["$role", "admin"]}, 1, 0]}
                        }
                    }
                }
            ]
            
            result = await self.aggregate(pipeline)
            return result[0] if result else {}
        except Exception as e:
            logger.error(f"Error getting user stats: {e}")
            return {}

    async def get_users_by_location(self, location: str) -> List[Dict[str, Any]]:
        """Get users by location"""
        try:
            filter_dict = {"location": {"$regex": location, "$options": "i"}}
            return await self.get_many(filter_dict)
        except Exception as e:
            logger.error(f"Error getting users by location: {e}")
            return []

    async def get_recent_users(self, days: int = 7, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recently registered users"""
        try:
            from datetime import timedelta
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            filter_dict = {"created_at": {"$gte": cutoff_date}}
            return await self.get_many(filter_dict, limit=limit, sort_by="created_at")
        except Exception as e:
            logger.error(f"Error getting recent users: {e}")
            return []

