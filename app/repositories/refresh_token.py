from typing import Optional, Dict, Any
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
from datetime import datetime, timedelta
import logging

from app.repositories.base import BaseRepository
from app.models.auth import RefreshTokenInDB

logger = logging.getLogger(__name__)


class RefreshTokenRepository(BaseRepository[RefreshTokenInDB]):
    def __init__(self, database: AsyncIOMotorDatabase):
        super().__init__(database, "refresh_tokens")

    async def create_refresh_token(
        self, 
        token: str, 
        user_id: str, 
        expires_in_days: int = 7
    ) -> Optional[str]:
        """Create a new refresh token"""
        try:
            expires_at = datetime.utcnow() + timedelta(days=expires_in_days)
            token_data = {
                "token": token,
                "user_id": ObjectId(user_id),
                "expires_at": expires_at,
                "revoked": False
            }
            
            return await self.create(token_data)
        except Exception as e:
            logger.error(f"Error creating refresh token: {e}")
            return None

    async def get_by_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Get refresh token by token string"""
        return await self.get_by_field("token", token)

    async def get_by_user_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get active refresh token by user ID"""
        try:
            if not ObjectId.is_valid(user_id):
                return None
            
            filter_dict = {
                "user_id": ObjectId(user_id),
                "revoked": False,
                "expires_at": {"$gt": datetime.utcnow()}
            }
            
            document = await self.collection.find_one(
                filter_dict,
                sort=[("created_at", -1)]  # Get the most recent one
            )
            
            if document:
                document["_id"] = str(document["_id"])
                document["user_id"] = str(document["user_id"])
            
            return document
        except Exception as e:
            logger.error(f"Error getting refresh token by user ID: {e}")
            return None

    async def revoke_token(self, token: str) -> bool:
        """Revoke a refresh token"""
        try:
            result = await self.collection.update_one(
                {"token": token},
                {
                    "$set": {
                        "revoked": True,
                        "revoked_at": datetime.utcnow(),
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Error revoking refresh token: {e}")
            return False

    async def revoke_all_user_tokens(self, user_id: str) -> int:
        """Revoke all refresh tokens for a user"""
        try:
            if not ObjectId.is_valid(user_id):
                return 0
            
            result = await self.collection.update_many(
                {
                    "user_id": ObjectId(user_id),
                    "revoked": False
                },
                {
                    "$set": {
                        "revoked": True,
                        "revoked_at": datetime.utcnow(),
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            return result.modified_count
        except Exception as e:
            logger.error(f"Error revoking all user tokens: {e}")
            return 0

    async def is_token_valid(self, token: str) -> bool:
        """Check if refresh token is valid"""
        try:
            token_doc = await self.collection.find_one({
                "token": token,
                "revoked": False,
                "expires_at": {"$gt": datetime.utcnow()}
            })
            return token_doc is not None
        except Exception as e:
            logger.error(f"Error checking token validity: {e}")
            return False

    async def cleanup_expired_tokens(self) -> int:
        """Remove expired refresh tokens"""
        try:
            result = await self.collection.delete_many({
                "expires_at": {"$lt": datetime.utcnow()}
            })
            logger.info(f"Cleaned up {result.deleted_count} expired refresh tokens")
            return result.deleted_count
        except Exception as e:
            logger.error(f"Error cleaning up expired tokens: {e}")
            return 0

    async def get_user_tokens(self, user_id: str, include_revoked: bool = False) -> list:
        """Get all tokens for a user"""
        try:
            if not ObjectId.is_valid(user_id):
                return []
            
            filter_dict = {"user_id": ObjectId(user_id)}
            if not include_revoked:
                filter_dict["revoked"] = False
            
            cursor = self.collection.find(filter_dict).sort("created_at", -1)
            tokens = await cursor.to_list(length=None)
            
            for token in tokens:
                token["_id"] = str(token["_id"])
                token["user_id"] = str(token["user_id"])
            
            return tokens
        except Exception as e:
            logger.error(f"Error getting user tokens: {e}")
            return []

    async def get_token_stats(self) -> Dict[str, Any]:
        """Get refresh token statistics"""
        try:
            pipeline = [
                {
                    "$group": {
                        "_id": None,
                        "total_tokens": {"$sum": 1},
                        "active_tokens": {
                            "$sum": {
                                "$cond": [
                                    {
                                        "$and": [
                                            {"$eq": ["$revoked", False]},
                                            {"$gt": ["$expires_at", datetime.utcnow()]}
                                        ]
                                    },
                                    1,
                                    0
                                ]
                            }
                        },
                        "revoked_tokens": {
                            "$sum": {"$cond": ["$revoked", 1, 0]}
                        },
                        "expired_tokens": {
                            "$sum": {
                                "$cond": [
                                    {"$lt": ["$expires_at", datetime.utcnow()]},
                                    1,
                                    0
                                ]
                            }
                        }
                    }
                }
            ]
            
            result = await self.aggregate(pipeline)
            return result[0] if result else {}
        except Exception as e:
            logger.error(f"Error getting token stats: {e}")
            return {}

