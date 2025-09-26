from typing import Optional, List, Dict, Any
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
from datetime import datetime
import logging

from app.repositories.base import BaseRepository
from app.models.book import BookInDB, BookCreate, BookUpdate, BookSearchFilters

logger = logging.getLogger(__name__)


class BookRepository(BaseRepository[BookInDB]):
    def __init__(self, database: AsyncIOMotorDatabase):
        super().__init__(database, "books")

    async def create_book(self, book_data: BookCreate, seller_id: str) -> Optional[str]:
        """Create a new book listing"""
        try:
            book_dict = book_data.dict()
            book_dict["seller_id"] = ObjectId(seller_id)
            book_dict["status"] = "under_review"
            book_dict["views"] = 0
            book_dict["favorites"] = 0
            
            return await self.create(book_dict)
        except Exception as e:
            logger.error(f"Error creating book: {e}")
            return None

    async def update_book(self, book_id: str, book_data: BookUpdate, seller_id: str = None) -> bool:
        """Update book information"""
        try:
            update_dict = {k: v for k, v in book_data.dict().items() if v is not None}
            if not update_dict:
                return True
            
            # If seller_id is provided, ensure only the seller can update
            filter_dict = {"_id": ObjectId(book_id)}
            if seller_id:
                filter_dict["seller_id"] = ObjectId(seller_id)
            
            result = await self.collection.update_one(
                filter_dict,
                {"$set": {**update_dict, "updated_at": datetime.utcnow()}}
            )
            
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Error updating book: {e}")
            return False

    async def get_book_with_seller(self, book_id: str) -> Optional[Dict[str, Any]]:
        """Get book with seller information"""
        try:
            if not ObjectId.is_valid(book_id):
                return None
            
            pipeline = [
                {"$match": {"_id": ObjectId(book_id)}},
                {
                    "$lookup": {
                        "from": "users",
                        "localField": "seller_id",
                        "foreignField": "_id",
                        "as": "seller"
                    }
                },
                {"$unwind": "$seller"},
                {
                    "$project": {
                        "_id": 1,
                        "title": 1,
                        "author": 1,
                        "isbn": 1,
                        "class_level": 1,
                        "subject": 1,
                        "publication": 1,
                        "edition": 1,
                        "publication_year": 1,
                        "category": 1,
                        "condition": 1,
                        "price": 1,
                        "original_price": 1,
                        "description": 1,
                        "location": 1,
                        "images": 1,
                        "tags": 1,
                        "status": 1,
                        "views": 1,
                        "favorites": 1,
                        "created_at": 1,
                        "updated_at": 1,
                        "sold_at": 1,
                        "buyer_id": 1,
                        "seller_id": "$seller._id",
                        "seller_name": "$seller.name",
                        "seller_email": "$seller.email",
                        "seller_phone": "$seller.phone",
                        "seller_location": "$seller.location",
                        "seller_image": "$seller.profile_image"
                    }
                }
            ]
            
            result = await self.aggregate(pipeline)
            if result:
                book = result[0]
                book["_id"] = str(book["_id"])
                book["seller_id"] = str(book["seller_id"])
                if book.get("buyer_id"):
                    book["buyer_id"] = str(book["buyer_id"])
                return book
            
            return None
        except Exception as e:
            logger.error(f"Error getting book with seller: {e}")
            return None

    async def search_books(
        self,
        filters: BookSearchFilters,
        skip: int = 0,
        limit: int = 20,
        sort_by: str = "created_at",
        sort_order: int = -1
    ) -> List[Dict[str, Any]]:
        """Search books with filters"""
        try:
            # Build filter query
            filter_dict = {"status": "available"}
            
            # Text search
            if filters.query:
                filter_dict["$text"] = {"$search": filters.query}
            
            # Exact match filters
            if filters.class_level:
                filter_dict["class_level"] = filters.class_level
            
            if filters.subject:
                filter_dict["subject"] = {"$regex": filters.subject, "$options": "i"}
            
            if filters.publication:
                filter_dict["publication"] = {"$regex": filters.publication, "$options": "i"}
            
            if filters.location:
                filter_dict["location"] = {"$regex": filters.location, "$options": "i"}
            
            if filters.seller_id:
                filter_dict["seller_id"] = ObjectId(filters.seller_id)
            
            # Array filters
            if filters.condition:
                filter_dict["condition"] = {"$in": filters.condition}
            
            if filters.category:
                filter_dict["category"] = {"$in": filters.category}
            
            if filters.tags:
                filter_dict["tags"] = {"$in": filters.tags}
            
            # Price range
            if filters.min_price is not None or filters.max_price is not None:
                price_filter = {}
                if filters.min_price is not None:
                    price_filter["$gte"] = filters.min_price
                if filters.max_price is not None:
                    price_filter["$lte"] = filters.max_price
                filter_dict["price"] = price_filter
            
            # Execute search with aggregation to include seller info
            pipeline = [
                {"$match": filter_dict},
                {
                    "$lookup": {
                        "from": "users",
                        "localField": "seller_id",
                        "foreignField": "_id",
                        "as": "seller"
                    }
                },
                {"$unwind": "$seller"},
                {
                    "$project": {
                        "_id": 1,
                        "title": 1,
                        "author": 1,
                        "isbn": 1,
                        "class_level": 1,
                        "subject": 1,
                        "publication": 1,
                        "edition": 1,
                        "publication_year": 1,
                        "category": 1,
                        "condition": 1,
                        "price": 1,
                        "original_price": 1,
                        "description": 1,
                        "location": 1,
                        "images": 1,
                        "tags": 1,
                        "status": 1,
                        "views": 1,
                        "favorites": 1,
                        "created_at": 1,
                        "updated_at": 1,
                        "seller_id": "$seller._id",
                        "seller_name": "$seller.name",
                        "seller_location": "$seller.location",
                        "score": {"$meta": "textScore"} if filters.query else None
                    }
                }
            ]
            
            # Add sorting
            if filters.query:
                pipeline.append({"$sort": {"score": {"$meta": "textScore"}}})
            else:
                pipeline.append({"$sort": {sort_by: sort_order}})
            
            # Add pagination
            pipeline.extend([
                {"$skip": skip},
                {"$limit": limit}
            ])
            
            books = await self.aggregate(pipeline)
            
            # Convert ObjectIds to strings
            for book in books:
                book["_id"] = str(book["_id"])
                book["seller_id"] = str(book["seller_id"])
            
            return books
        except Exception as e:
            logger.error(f"Error searching books: {e}")
            return []

    async def get_books_by_seller(
        self,
        seller_id: str,
        status: str = None,
        skip: int = 0,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """Get books by seller"""
        try:
            if not ObjectId.is_valid(seller_id):
                return []
            
            filter_dict = {"seller_id": ObjectId(seller_id)}
            if status:
                filter_dict["status"] = status
            
            return await self.get_many(filter_dict, skip, limit)
        except Exception as e:
            logger.error(f"Error getting books by seller: {e}")
            return []

    async def increment_views(self, book_id: str) -> bool:
        """Increment book view count"""
        try:
            if not ObjectId.is_valid(book_id):
                return False
            
            result = await self.collection.update_one(
                {"_id": ObjectId(book_id)},
                {"$inc": {"views": 1}, "$set": {"updated_at": datetime.utcnow()}}
            )
            
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Error incrementing views: {e}")
            return False

    async def update_status(self, book_id: str, status: str, admin_notes: str = None) -> bool:
        """Update book status"""
        try:
            if not ObjectId.is_valid(book_id):
                return False
            
            update_data = {
                "status": status,
                "updated_at": datetime.utcnow()
            }
            
            if admin_notes:
                update_data["admin_notes"] = admin_notes
            
            if status == "sold":
                update_data["sold_at"] = datetime.utcnow()
            
            result = await self.collection.update_one(
                {"_id": ObjectId(book_id)},
                {"$set": update_data}
            )
            
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Error updating book status: {e}")
            return False

    async def mark_as_sold(self, book_id: str, buyer_id: str) -> bool:
        """Mark book as sold"""
        try:
            if not ObjectId.is_valid(book_id) or not ObjectId.is_valid(buyer_id):
                return False
            
            result = await self.collection.update_one(
                {"_id": ObjectId(book_id)},
                {
                    "$set": {
                        "status": "sold",
                        "buyer_id": ObjectId(buyer_id),
                        "sold_at": datetime.utcnow(),
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Error marking book as sold: {e}")
            return False

    async def get_book_stats(self) -> Dict[str, Any]:
        """Get book statistics"""
        try:
            pipeline = [
                {
                    "$group": {
                        "_id": None,
                        "total_books": {"$sum": 1},
                        "available_books": {
                            "$sum": {"$cond": [{"$eq": ["$status", "available"]}, 1, 0]}
                        },
                        "sold_books": {
                            "$sum": {"$cond": [{"$eq": ["$status", "sold"]}, 1, 0]}
                        },
                        "pending_books": {
                            "$sum": {"$cond": [{"$eq": ["$status", "pending"]}, 1, 0]}
                        },
                        "under_review_books": {
                            "$sum": {"$cond": [{"$eq": ["$status", "under_review"]}, 1, 0]}
                        },
                        "average_price": {"$avg": "$price"},
                        "total_views": {"$sum": "$views"}
                    }
                }
            ]
            
            result = await self.aggregate(pipeline)
            stats = result[0] if result else {}
            
            # Get books by condition
            condition_pipeline = [
                {"$group": {"_id": "$condition", "count": {"$sum": 1}}}
            ]
            condition_stats = await self.aggregate(condition_pipeline)
            stats["books_by_condition"] = {item["_id"]: item["count"] for item in condition_stats}
            
            # Get books by category
            category_pipeline = [
                {"$group": {"_id": "$category", "count": {"$sum": 1}}}
            ]
            category_stats = await self.aggregate(category_pipeline)
            stats["books_by_category"] = {item["_id"]: item["count"] for item in category_stats}
            
            # Get books by class
            class_pipeline = [
                {"$group": {"_id": "$class_level", "count": {"$sum": 1}}}
            ]
            class_stats = await self.aggregate(class_pipeline)
            stats["books_by_class"] = {item["_id"]: item["count"] for item in class_stats}
            
            return stats
        except Exception as e:
            logger.error(f"Error getting book stats: {e}")
            return {}

    async def get_similar_books(self, book_id: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Get similar books based on subject, class, and publication"""
        try:
            book = await self.get_by_id(book_id)
            if not book:
                return []
            
            filter_dict = {
                "_id": {"$ne": ObjectId(book_id)},
                "status": "available",
                "$or": [
                    {"subject": book["subject"]},
                    {"class_level": book["class_level"]},
                    {"publication": book["publication"]}
                ]
            }
            
            return await self.get_many(filter_dict, limit=limit)
        except Exception as e:
            logger.error(f"Error getting similar books: {e}")
            return []

    async def get_recent_books(self, days: int = 7, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recently added books"""
        try:
            from datetime import timedelta
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            filter_dict = {
                "created_at": {"$gte": cutoff_date},
                "status": "available"
            }
            
            return await self.get_many(filter_dict, limit=limit, sort_by="created_at")
        except Exception as e:
            logger.error(f"Error getting recent books: {e}")
            return []

    async def get_popular_books(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get popular books based on views"""
        try:
            filter_dict = {"status": "available"}
            return await self.get_many(filter_dict, limit=limit, sort_by="views")
        except Exception as e:
            logger.error(f"Error getting popular books: {e}")
            return []

