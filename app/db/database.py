from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


class Database:
    client: AsyncIOMotorClient = None
    database: AsyncIOMotorDatabase = None


db = Database()


async def get_database() -> AsyncIOMotorDatabase:
    """Get database instance"""
    return db.database


async def connect_to_mongo():
    """Create database connection"""
    logger.info("Connecting to MongoDB...")
    db.client = AsyncIOMotorClient(settings.MONGODB_URL)
    db.database = db.client[settings.DATABASE_NAME]
    logger.info("Connected to MongoDB successfully")


async def close_mongo_connection():
    """Close database connection"""
    logger.info("Closing connection to MongoDB...")
    db.client.close()
    logger.info("Disconnected from MongoDB")


async def create_indexes():
    """Create database indexes for better performance"""
    logger.info("Creating database indexes...")
    
    # Users collection indexes
    await db.database.users.create_index("email", unique=True)
    await db.database.users.create_index("phone", unique=True, sparse=True)
    await db.database.users.create_index("google_id", unique=True, sparse=True)
    
    # Books collection indexes
    await db.database.books.create_index([
        ("title", "text"),
        ("author", "text"),
        ("subject", "text"),
        ("publication", "text")
    ])
    await db.database.books.create_index("class_level")
    await db.database.books.create_index("subject")
    await db.database.books.create_index("publication")
    await db.database.books.create_index("condition")
    await db.database.books.create_index("price")
    await db.database.books.create_index("location")
    await db.database.books.create_index("seller_id")
    await db.database.books.create_index("status")
    await db.database.books.create_index("created_at")
    
    # Chats collection indexes
    await db.database.chats.create_index([("buyer_id", 1), ("seller_id", 1)])
    await db.database.chats.create_index("book_id")
    await db.database.chats.create_index("updated_at")
    
    # Messages collection indexes
    await db.database.messages.create_index("chat_id")
    await db.database.messages.create_index("created_at")
    
    # Notifications collection indexes
    await db.database.notifications.create_index("user_id")
    await db.database.notifications.create_index("created_at")
    await db.database.notifications.create_index("read")
    
    # Refresh tokens collection indexes
    await db.database.refresh_tokens.create_index("token", unique=True)
    await db.database.refresh_tokens.create_index("user_id")
    await db.database.refresh_tokens.create_index("expires_at")
    
    logger.info("Database indexes created successfully")

