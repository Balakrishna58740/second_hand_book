from typing import List, Optional
from pydantic import BaseSettings, validator
from decouple import config


class Settings(BaseSettings):
    # Application Settings
    APP_NAME: str = config("APP_NAME", default="Second-Hand Books API")
    APP_VERSION: str = config("APP_VERSION", default="1.0.0")
    DEBUG: bool = config("DEBUG", default=True, cast=bool)
    HOST: str = config("HOST", default="0.0.0.0")
    PORT: int = config("PORT", default=8000, cast=int)
    
    # Database Configuration
    MONGODB_URL: str = config("MONGODB_URL", default="mongodb://localhost:27017")
    DATABASE_NAME: str = config("DATABASE_NAME", default="secondhand_books_db")
    
    # JWT Configuration
    SECRET_KEY: str = config("SECRET_KEY", default="your-super-secret-key-change-this-in-production")
    ALGORITHM: str = config("ALGORITHM", default="HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = config("ACCESS_TOKEN_EXPIRE_MINUTES", default=30, cast=int)
    REFRESH_TOKEN_EXPIRE_DAYS: int = config("REFRESH_TOKEN_EXPIRE_DAYS", default=7, cast=int)
    
    # Google OAuth Configuration
    GOOGLE_CLIENT_ID: Optional[str] = config("GOOGLE_CLIENT_ID", default=None)
    GOOGLE_CLIENT_SECRET: Optional[str] = config("GOOGLE_CLIENT_SECRET", default=None)
    GOOGLE_REDIRECT_URI: Optional[str] = config("GOOGLE_REDIRECT_URI", default=None)
    
    # Cloud Storage Configuration
    CLOUDINARY_CLOUD_NAME: Optional[str] = config("CLOUDINARY_CLOUD_NAME", default=None)
    CLOUDINARY_API_KEY: Optional[str] = config("CLOUDINARY_API_KEY", default=None)
    CLOUDINARY_API_SECRET: Optional[str] = config("CLOUDINARY_API_SECRET", default=None)
    
    # Email Configuration
    MAIL_USERNAME: Optional[str] = config("MAIL_USERNAME", default=None)
    MAIL_PASSWORD: Optional[str] = config("MAIL_PASSWORD", default=None)
    MAIL_FROM: Optional[str] = config("MAIL_FROM", default=None)
    MAIL_PORT: int = config("MAIL_PORT", default=587, cast=int)
    MAIL_SERVER: str = config("MAIL_SERVER", default="smtp.gmail.com")
    MAIL_FROM_NAME: str = config("MAIL_FROM_NAME", default="Second-Hand Books Platform")
    
    # CORS Configuration
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:8080",
        "http://localhost:8000",
        "https://yourdomain.com"
    ]
    
    # Pagination
    DEFAULT_PAGE_SIZE: int = config("DEFAULT_PAGE_SIZE", default=20, cast=int)
    MAX_PAGE_SIZE: int = config("MAX_PAGE_SIZE", default=100, cast=int)
    
    # File Upload
    MAX_FILE_SIZE_MB: int = config("MAX_FILE_SIZE_MB", default=10, cast=int)
    ALLOWED_IMAGE_EXTENSIONS: List[str] = ["jpg", "jpeg", "png", "webp"]
    
    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = config("RATE_LIMIT_PER_MINUTE", default=60, cast=int)
    
    # Logging
    LOG_LEVEL: str = config("LOG_LEVEL", default="INFO")
    
    @validator("ALLOWED_ORIGINS", pre=True)
    def assemble_cors_origins(cls, v):
        if isinstance(v, str):
            return [i.strip() for i in v.split(",")]
        return v
    
    class Config:
        case_sensitive = True
        env_file = ".env"


# Create settings instance
settings = Settings()

