from typing import Optional, List, Dict, Any
import logging

from app.models.book import BookCreate, BookUpdate, BookSearchFilters
from app.repositories.book import BookRepository
from app.repositories.user import UserRepository

logger = logging.getLogger(__name__)


class BookService:
    def __init__(self, book_repo: BookRepository, user_repo: UserRepository):
        self.book_repo = book_repo
        self.user_repo = user_repo

    async def create_book(self, book_data: BookCreate, seller_id: str) -> Optional[Dict[str, Any]]:
        """Create a new book listing"""
        try:
            # Verify seller exists
            seller = await self.user_repo.get_by_id(seller_id)
            if not seller:
                return {"error": "Seller not found"}

            # Create book
            book_id = await self.book_repo.create_book(book_data, seller_id)
            if not book_id:
                return {"error": "Failed to create book listing"}

            # Get created book with seller info
            book = await self.book_repo.get_book_with_seller(book_id)
            if not book:
                return {"error": "Failed to retrieve created book"}

            return {
                "book": self._format_book_response(book),
                "message": "Book listing created successfully"
            }

        except Exception as e:
            logger.error(f"Error creating book: {e}")
            return {"error": "Book creation failed"}

    async def get_book(self, book_id: str, user_id: str = None) -> Optional[Dict[str, Any]]:
        """Get book by ID with seller information"""
        try:
            book = await self.book_repo.get_book_with_seller(book_id)
            if not book:
                return {"error": "Book not found"}

            # Increment view count if not the seller viewing
            if user_id and str(book["seller_id"]) != user_id:
                await self.book_repo.increment_views(book_id)
                book["views"] = book.get("views", 0) + 1

            return {
                "book": self._format_book_response(book),
                "message": "Book retrieved successfully"
            }

        except Exception as e:
            logger.error(f"Error getting book: {e}")
            return {"error": "Failed to retrieve book"}

    async def update_book(
        self, 
        book_id: str, 
        book_data: BookUpdate, 
        user_id: str
    ) -> Optional[Dict[str, Any]]:
        """Update book listing"""
        try:
            # Check if book exists and user is the seller
            book = await self.book_repo.get_by_id(book_id)
            if not book:
                return {"error": "Book not found"}

            if str(book["seller_id"]) != user_id:
                return {"error": "Not authorized to update this book"}

            # Update book
            success = await self.book_repo.update_book(book_id, book_data, user_id)
            if not success:
                return {"error": "Failed to update book"}

            # Get updated book
            updated_book = await self.book_repo.get_book_with_seller(book_id)
            if not updated_book:
                return {"error": "Failed to retrieve updated book"}

            return {
                "book": self._format_book_response(updated_book),
                "message": "Book updated successfully"
            }

        except Exception as e:
            logger.error(f"Error updating book: {e}")
            return {"error": "Book update failed"}

    async def delete_book(self, book_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Delete book listing"""
        try:
            # Check if book exists and user is the seller
            book = await self.book_repo.get_by_id(book_id)
            if not book:
                return {"error": "Book not found"}

            if str(book["seller_id"]) != user_id:
                return {"error": "Not authorized to delete this book"}

            # Delete book
            success = await self.book_repo.delete_by_id(book_id)
            if not success:
                return {"error": "Failed to delete book"}

            return {"message": "Book deleted successfully"}

        except Exception as e:
            logger.error(f"Error deleting book: {e}")
            return {"error": "Book deletion failed"}

    async def search_books(
        self,
        filters: BookSearchFilters,
        page: int = 1,
        size: int = 20,
        sort_by: str = "created_at",
        sort_order: str = "desc"
    ) -> Dict[str, Any]:
        """Search books with filters and pagination"""
        try:
            skip = (page - 1) * size
            sort_direction = -1 if sort_order == "desc" else 1

            # Get books
            books = await self.book_repo.search_books(
                filters, skip, size, sort_by, sort_direction
            )

            # Get total count for pagination
            # Note: This is a simplified count, in production you might want to optimize this
            total = await self.book_repo.count({"status": "available"})
            pages = (total + size - 1) // size

            # Format books
            formatted_books = [self._format_book_response(book) for book in books]

            return {
                "books": formatted_books,
                "pagination": {
                    "page": page,
                    "size": size,
                    "total": total,
                    "pages": pages
                },
                "message": "Books retrieved successfully"
            }

        except Exception as e:
            logger.error(f"Error searching books: {e}")
            return {
                "books": [],
                "pagination": {"page": page, "size": size, "total": 0, "pages": 0},
                "error": "Search failed"
            }

    async def get_user_books(
        self,
        user_id: str,
        status: str = None,
        page: int = 1,
        size: int = 20
    ) -> Dict[str, Any]:
        """Get books by user"""
        try:
            skip = (page - 1) * size

            books = await self.book_repo.get_books_by_seller(user_id, status, skip, size)
            total = await self.book_repo.count({"seller_id": user_id})
            pages = (total + size - 1) // size

            formatted_books = [self._format_book_response(book) for book in books]

            return {
                "books": formatted_books,
                "pagination": {
                    "page": page,
                    "size": size,
                    "total": total,
                    "pages": pages
                },
                "message": "User books retrieved successfully"
            }

        except Exception as e:
            logger.error(f"Error getting user books: {e}")
            return {
                "books": [],
                "pagination": {"page": page, "size": size, "total": 0, "pages": 0},
                "error": "Failed to retrieve user books"
            }

    async def mark_book_sold(self, book_id: str, seller_id: str, buyer_id: str) -> Optional[Dict[str, Any]]:
        """Mark book as sold"""
        try:
            # Verify book exists and user is the seller
            book = await self.book_repo.get_by_id(book_id)
            if not book:
                return {"error": "Book not found"}

            if str(book["seller_id"]) != seller_id:
                return {"error": "Not authorized to update this book"}

            if book["status"] != "available":
                return {"error": "Book is not available for sale"}

            # Mark as sold
            success = await self.book_repo.mark_as_sold(book_id, buyer_id)
            if not success:
                return {"error": "Failed to mark book as sold"}

            return {"message": "Book marked as sold successfully"}

        except Exception as e:
            logger.error(f"Error marking book as sold: {e}")
            return {"error": "Failed to mark book as sold"}

    async def get_similar_books(self, book_id: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Get similar books"""
        try:
            books = await self.book_repo.get_similar_books(book_id, limit)
            return [self._format_book_response(book) for book in books]
        except Exception as e:
            logger.error(f"Error getting similar books: {e}")
            return []

    async def get_recent_books(self, days: int = 7, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recently added books"""
        try:
            books = await self.book_repo.get_recent_books(days, limit)
            return [self._format_book_response(book) for book in books]
        except Exception as e:
            logger.error(f"Error getting recent books: {e}")
            return []

    async def get_popular_books(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get popular books"""
        try:
            books = await self.book_repo.get_popular_books(limit)
            return [self._format_book_response(book) for book in books]
        except Exception as e:
            logger.error(f"Error getting popular books: {e}")
            return []

    async def get_book_stats(self) -> Dict[str, Any]:
        """Get book statistics"""
        try:
            return await self.book_repo.get_book_stats()
        except Exception as e:
            logger.error(f"Error getting book stats: {e}")
            return {}

    async def approve_book(self, book_id: str, admin_notes: str = None) -> Optional[Dict[str, Any]]:
        """Approve book listing (admin only)"""
        try:
            success = await self.book_repo.update_status(book_id, "available", admin_notes)
            if not success:
                return {"error": "Failed to approve book"}

            return {"message": "Book approved successfully"}

        except Exception as e:
            logger.error(f"Error approving book: {e}")
            return {"error": "Book approval failed"}

    async def reject_book(self, book_id: str, admin_notes: str = None) -> Optional[Dict[str, Any]]:
        """Reject book listing (admin only)"""
        try:
            success = await self.book_repo.update_status(book_id, "removed", admin_notes)
            if not success:
                return {"error": "Failed to reject book"}

            return {"message": "Book rejected successfully"}

        except Exception as e:
            logger.error(f"Error rejecting book: {e}")
            return {"error": "Book rejection failed"}

    def _format_book_response(self, book: Dict[str, Any]) -> Dict[str, Any]:
        """Format book data for response"""
        return {
            "id": book["_id"],
            "title": book["title"],
            "author": book["author"],
            "isbn": book.get("isbn"),
            "class_level": book["class_level"],
            "subject": book["subject"],
            "publication": book["publication"],
            "edition": book.get("edition"),
            "publication_year": book.get("publication_year"),
            "category": book["category"],
            "condition": book["condition"],
            "price": book["price"],
            "original_price": book.get("original_price"),
            "description": book.get("description"),
            "location": book["location"],
            "images": book.get("images", []),
            "tags": book.get("tags", []),
            "status": book["status"],
            "views": book.get("views", 0),
            "favorites": book.get("favorites", 0),
            "created_at": book["created_at"],
            "updated_at": book["updated_at"],
            "sold_at": book.get("sold_at"),
            "seller": {
                "id": book["seller_id"],
                "name": book.get("seller_name"),
                "email": book.get("seller_email"),
                "phone": book.get("seller_phone"),
                "location": book.get("seller_location"),
                "image": book.get("seller_image")
            } if book.get("seller_name") else None
        }

