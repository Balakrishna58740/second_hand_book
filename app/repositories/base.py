from typing import Optional, List, Dict, Any, Type, TypeVar, Generic
from abc import ABC, abstractmethod
from motor.motor_asyncio import AsyncIOMotorCollection, AsyncIOMotorDatabase
from bson import ObjectId
from pymongo import ASCENDING, DESCENDING
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

T = TypeVar('T')


class BaseRepository(Generic[T], ABC):
    def __init__(self, database: AsyncIOMotorDatabase, collection_name: str):
        self.database = database
        self.collection: AsyncIOMotorCollection = database[collection_name]
        self.collection_name = collection_name

    async def create(self, data: Dict[str, Any]) -> Optional[str]:
        """Create a new document"""
        try:
            data["created_at"] = datetime.utcnow()
            data["updated_at"] = datetime.utcnow()
            result = await self.collection.insert_one(data)
            logger.info(f"Created document in {self.collection_name}: {result.inserted_id}")
            return str(result.inserted_id)
        except Exception as e:
            logger.error(f"Error creating document in {self.collection_name}: {e}")
            return None

    async def get_by_id(self, id: str) -> Optional[Dict[str, Any]]:
        """Get document by ID"""
        try:
            if not ObjectId.is_valid(id):
                return None
            document = await self.collection.find_one({"_id": ObjectId(id)})
            if document:
                document["_id"] = str(document["_id"])
            return document
        except Exception as e:
            logger.error(f"Error getting document by ID in {self.collection_name}: {e}")
            return None

    async def get_by_field(self, field: str, value: Any) -> Optional[Dict[str, Any]]:
        """Get document by field value"""
        try:
            document = await self.collection.find_one({field: value})
            if document:
                document["_id"] = str(document["_id"])
            return document
        except Exception as e:
            logger.error(f"Error getting document by field in {self.collection_name}: {e}")
            return None

    async def get_many(
        self,
        filter_dict: Dict[str, Any] = None,
        skip: int = 0,
        limit: int = 20,
        sort_by: str = "created_at",
        sort_order: int = DESCENDING
    ) -> List[Dict[str, Any]]:
        """Get multiple documents with pagination and sorting"""
        try:
            filter_dict = filter_dict or {}
            cursor = self.collection.find(filter_dict)
            
            if sort_by:
                cursor = cursor.sort(sort_by, sort_order)
            
            cursor = cursor.skip(skip).limit(limit)
            documents = await cursor.to_list(length=limit)
            
            for doc in documents:
                doc["_id"] = str(doc["_id"])
            
            return documents
        except Exception as e:
            logger.error(f"Error getting documents in {self.collection_name}: {e}")
            return []

    async def update_by_id(self, id: str, update_data: Dict[str, Any]) -> bool:
        """Update document by ID"""
        try:
            if not ObjectId.is_valid(id):
                return False
            
            update_data["updated_at"] = datetime.utcnow()
            result = await self.collection.update_one(
                {"_id": ObjectId(id)},
                {"$set": update_data}
            )
            logger.info(f"Updated document in {self.collection_name}: {id}")
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Error updating document in {self.collection_name}: {e}")
            return False

    async def delete_by_id(self, id: str) -> bool:
        """Delete document by ID"""
        try:
            if not ObjectId.is_valid(id):
                return False
            
            result = await self.collection.delete_one({"_id": ObjectId(id)})
            logger.info(f"Deleted document in {self.collection_name}: {id}")
            return result.deleted_count > 0
        except Exception as e:
            logger.error(f"Error deleting document in {self.collection_name}: {e}")
            return False

    async def count(self, filter_dict: Dict[str, Any] = None) -> int:
        """Count documents matching filter"""
        try:
            filter_dict = filter_dict or {}
            count = await self.collection.count_documents(filter_dict)
            return count
        except Exception as e:
            logger.error(f"Error counting documents in {self.collection_name}: {e}")
            return 0

    async def exists(self, filter_dict: Dict[str, Any]) -> bool:
        """Check if document exists"""
        try:
            count = await self.collection.count_documents(filter_dict, limit=1)
            return count > 0
        except Exception as e:
            logger.error(f"Error checking document existence in {self.collection_name}: {e}")
            return False

    async def bulk_create(self, documents: List[Dict[str, Any]]) -> List[str]:
        """Create multiple documents"""
        try:
            now = datetime.utcnow()
            for doc in documents:
                doc["created_at"] = now
                doc["updated_at"] = now
            
            result = await self.collection.insert_many(documents)
            logger.info(f"Bulk created {len(result.inserted_ids)} documents in {self.collection_name}")
            return [str(id) for id in result.inserted_ids]
        except Exception as e:
            logger.error(f"Error bulk creating documents in {self.collection_name}: {e}")
            return []

    async def bulk_update(self, updates: List[Dict[str, Any]]) -> int:
        """Update multiple documents"""
        try:
            operations = []
            for update in updates:
                if "_id" in update and "data" in update:
                    update["data"]["updated_at"] = datetime.utcnow()
                    operations.append({
                        "updateOne": {
                            "filter": {"_id": ObjectId(update["_id"])},
                            "update": {"$set": update["data"]}
                        }
                    })
            
            if operations:
                result = await self.collection.bulk_write(operations)
                logger.info(f"Bulk updated {result.modified_count} documents in {self.collection_name}")
                return result.modified_count
            return 0
        except Exception as e:
            logger.error(f"Error bulk updating documents in {self.collection_name}: {e}")
            return 0

    async def aggregate(self, pipeline: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Execute aggregation pipeline"""
        try:
            cursor = self.collection.aggregate(pipeline)
            results = await cursor.to_list(length=None)
            
            for result in results:
                if "_id" in result and isinstance(result["_id"], ObjectId):
                    result["_id"] = str(result["_id"])
            
            return results
        except Exception as e:
            logger.error(f"Error executing aggregation in {self.collection_name}: {e}")
            return []

    async def search_text(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Search documents using text index"""
        try:
            cursor = self.collection.find(
                {"$text": {"$search": query}},
                {"score": {"$meta": "textScore"}}
            ).sort([("score", {"$meta": "textScore"})]).limit(limit)
            
            documents = await cursor.to_list(length=limit)
            for doc in documents:
                doc["_id"] = str(doc["_id"])
            
            return documents
        except Exception as e:
            logger.error(f"Error searching text in {self.collection_name}: {e}")
            return []

