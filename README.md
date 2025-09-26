# Second-Hand Book Buying & Selling System - Backend API

A comprehensive FastAPI-based backend system for a second-hand book marketplace that connects students for buying and selling textbooks.

## 🚀 Features

### Core Functionality
- **User Management**: Registration, authentication, profile management
- **Book Management**: CRUD operations, advanced search, image uploads
- **Authentication**: JWT-based auth with refresh tokens, Google OAuth
- **Search & Filtering**: Advanced book search with multiple filters
- **Role-based Access**: Student and Admin roles with appropriate permissions

### Technical Features
- **FastAPI Framework**: Modern, fast, and well-documented API
- **MongoDB Database**: Flexible NoSQL database with Motor async driver
- **JWT Authentication**: Secure token-based authentication
- **Repository Pattern**: Clean separation of concerns
- **Comprehensive Validation**: Pydantic models for data validation
- **CORS Support**: Cross-origin resource sharing enabled
- **Async/Await**: Full asynchronous support for better performance

## 🏗️ Architecture

```
app/
├── api/v1/                 # API routes and endpoints
│   ├── endpoints/          # Individual endpoint modules
│   └── dependencies/       # Dependency injection modules
├── core/                   # Core functionality
│   ├── config.py          # Configuration settings
│   └── security.py        # Security utilities
├── db/                     # Database configuration
├── models/                 # Pydantic models
├── repositories/           # Data access layer
├── schemas/                # API schemas and DTOs
├── services/               # Business logic layer
└── utils/                  # Utility functions
```

## 📋 Prerequisites

- Python 3.11+
- MongoDB 4.4+
- pip (Python package manager)

## 🛠️ Installation & Setup

### 1. Clone the Repository
```bash
git clone <repository-url>
cd secondhand-books-backend
```

### 2. Create Virtual Environment
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Environment Configuration
```bash
cp .env.example .env
```

Edit the `.env` file with your configuration:

```env
# Application Settings
APP_NAME=Second-Hand Books API
DEBUG=True
HOST=0.0.0.0
PORT=8000

# Database
MONGODB_URL=mongodb://localhost:27017
DATABASE_NAME=secondhand_books_db

# JWT Configuration
SECRET_KEY=your-super-secret-key-change-this-in-production
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# Google OAuth (Optional)
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret

# Cloud Storage (Optional)
CLOUDINARY_CLOUD_NAME=your-cloudinary-cloud-name
CLOUDINARY_API_KEY=your-cloudinary-api-key
CLOUDINARY_API_SECRET=your-cloudinary-api-secret
```

### 5. Start MongoDB
Make sure MongoDB is running on your system:
```bash
# On macOS with Homebrew
brew services start mongodb-community

# On Ubuntu
sudo systemctl start mongod

# Using Docker
docker run -d -p 27017:27017 --name mongodb mongo:latest
```

### 6. Run the Application
```bash
# Development mode with auto-reload
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Or using Python directly
python -m app.main
```

The API will be available at:
- **API**: http://localhost:8000
- **Interactive Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 📚 API Documentation

### Authentication Endpoints
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - User login
- `POST /api/v1/auth/google` - Google OAuth login
- `POST /api/v1/auth/refresh` - Refresh access token
- `POST /api/v1/auth/logout` - User logout
- `GET /api/v1/auth/me` - Get current user info

### User Management
- `GET /api/v1/users/profile` - Get user profile
- `PUT /api/v1/users/profile` - Update user profile
- `GET /api/v1/users/{user_id}` - Get user by ID
- `POST /api/v1/users/upload-avatar` - Upload profile image

### Book Management
- `POST /api/v1/books/` - Create book listing
- `GET /api/v1/books/search` - Search books with filters
- `GET /api/v1/books/my-books` - Get current user's books
- `GET /api/v1/books/{book_id}` - Get book details
- `PUT /api/v1/books/{book_id}` - Update book listing
- `DELETE /api/v1/books/{book_id}` - Delete book listing
- `GET /api/v1/books/recent` - Get recently added books
- `GET /api/v1/books/popular` - Get popular books

### Search & Filtering
The search endpoint supports multiple filters:
- **Text Search**: `query` parameter for title, author, subject
- **Category Filters**: `class_level`, `subject`, `publication`
- **Condition**: `condition` (new, like_new, good, fair, poor)
- **Price Range**: `min_price`, `max_price`
- **Location**: `location` for geographical filtering
- **Tags**: `tags` for custom categorization

Example search request:
```
GET /api/v1/books/search?query=mathematics&class_level=12&min_price=100&max_price=500&condition=good&condition=like_new
```

## 🔐 Authentication

The API uses JWT (JSON Web Tokens) for authentication:

1. **Register/Login**: Get access and refresh tokens
2. **Access Token**: Short-lived (30 minutes) for API requests
3. **Refresh Token**: Long-lived (7 days) for getting new access tokens
4. **Authorization Header**: `Bearer <access_token>`

### Example Authentication Flow
```python
# 1. Register/Login
response = requests.post("/api/v1/auth/login", json={
    "email": "user@example.com",
    "password": "password123"
})
tokens = response.json()["data"]["tokens"]

# 2. Use access token for API requests
headers = {"Authorization": f"Bearer {tokens['access_token']}"}
response = requests.get("/api/v1/books/my-books", headers=headers)

# 3. Refresh token when access token expires
response = requests.post("/api/v1/auth/refresh", json={
    "refresh_token": tokens["refresh_token"]
})
```

## 🗄️ Database Schema

### Users Collection
```javascript
{
  _id: ObjectId,
  email: String (unique),
  name: String,
  hashed_password: String,
  phone: String (optional),
  school: String (optional),
  class_level: String (optional),
  location: String (optional),
  bio: String (optional),
  profile_image: String (optional),
  role: String (student/admin),
  status: String (active/inactive/blocked),
  google_id: String (optional),
  email_verified: Boolean,
  phone_verified: Boolean,
  created_at: Date,
  updated_at: Date,
  last_login: Date,
  login_count: Number
}
```

### Books Collection
```javascript
{
  _id: ObjectId,
  title: String,
  author: String,
  isbn: String (optional),
  class_level: String,
  subject: String,
  publication: String,
  edition: String (optional),
  publication_year: Number (optional),
  category: String,
  condition: String,
  price: Number,
  original_price: Number (optional),
  description: String (optional),
  location: String,
  images: Array,
  tags: Array,
  seller_id: ObjectId,
  status: String (available/sold/pending/under_review/removed),
  views: Number,
  favorites: Number,
  created_at: Date,
  updated_at: Date,
  sold_at: Date (optional),
  buyer_id: ObjectId (optional),
  admin_notes: String (optional)
}
```

## 🔧 Configuration

### Environment Variables
All configuration is handled through environment variables. See `.env.example` for all available options.

### Database Indexes
The application automatically creates the following indexes for optimal performance:
- Users: email, phone, google_id
- Books: text search, class_level, subject, publication, condition, price, location, seller_id, status

## 🚀 Deployment

### Using Docker (Recommended)
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Production Considerations
1. **Environment Variables**: Use secure secret management
2. **Database**: Use MongoDB Atlas or managed MongoDB service
3. **File Storage**: Configure Cloudinary for image uploads
4. **HTTPS**: Use reverse proxy (nginx) with SSL certificates
5. **Monitoring**: Add logging and monitoring solutions

## 🧪 Testing

```bash
# Run tests
pytest

# Run with coverage
pytest --cov=app tests/

# Run specific test file
pytest tests/test_auth.py
```

## 📝 API Examples

### Create a Book Listing
```python
import requests

headers = {"Authorization": "Bearer <access_token>"}
book_data = {
    "title": "Advanced Mathematics",
    "author": "John Smith",
    "class_level": "12",
    "subject": "Mathematics",
    "publication": "Oxford",
    "condition": "good",
    "price": 299.99,
    "location": "Mumbai",
    "description": "Well-maintained textbook for Class 12 Mathematics"
}

response = requests.post(
    "http://localhost:8000/api/v1/books/",
    json=book_data,
    headers=headers
)
```

### Search Books
```python
params = {
    "query": "mathematics",
    "class_level": "12",
    "min_price": 100,
    "max_price": 500,
    "condition": ["good", "like_new"],
    "page": 1,
    "size": 20
}

response = requests.get(
    "http://localhost:8000/api/v1/books/search",
    params=params
)
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:
- Create an issue in the repository
- Check the API documentation at `/docs`
- Review the code examples above

## 🔮 Future Enhancements

The current implementation provides a solid foundation. Future phases could include:
- Real-time chat system between buyers and sellers
- Push notifications for book matches and messages
- Admin dashboard for content moderation
- Advanced analytics and reporting
- Mobile app integration
- Payment gateway integration
- Book recommendation system

