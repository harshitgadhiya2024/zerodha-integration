# Zerodha Multi-User Integration API

A FastAPI-based multi-user integration system for Zerodha Kite Connect API with JWT authentication, MongoDB storage, and Redis caching.

## 📋 Features

- 🔐 **JWT-based Authentication** - Secure user authentication and authorization
- 👥 **Multi-User Support** - Support for multiple users with individual Zerodha accounts
- 🗄️ **MongoDB Integration** - Persistent storage for user data and credentials
- ⚡ **Redis Caching** - Fast caching for Zerodha API responses
- 📊 **Portfolio Management** - Fetch holdings, positions, funds, and orders
- 🤖 **Automated Login** - Playwright-based automated Zerodha login with TOTP
- 📝 **Comprehensive Logging** - Detailed logging for debugging and monitoring
- 🚀 **FastAPI Framework** - Modern, fast, and async API framework
- 🐳 **Docker Support** - Easy deployment with Docker and Docker Compose

## 🛠️ Prerequisites

### For Local Setup
- Python 3.11 or higher
- MongoDB (local or cloud instance)
- Redis server
- Zerodha Kite Connect API credentials

### For Docker Setup
- Docker
- Docker Compose (optional, for multi-container setup)

## 📦 Installation

### Option 1: Local Setup

#### 1. Clone the Repository
```bash
git clone <repository-url>
cd zerodha-integrations
```

#### 2. Create Virtual Environment
```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
# On Linux/Mac:
source venv/bin/activate
# On Windows:
venv\Scripts\activate
```

#### 3. Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt

# Install Playwright browsers (for automation features)
playwright install chromium
```

#### 4. Setup MongoDB
```bash
# Install MongoDB (Ubuntu/Debian)
sudo apt-get install -y mongodb

# Start MongoDB service
sudo systemctl start mongodb
sudo systemctl enable mongodb

# Or use MongoDB Atlas (cloud) - get connection string from mongodb.com
```

#### 5. Setup Redis
```bash
# Install Redis (Ubuntu/Debian)
sudo apt-get install -y redis-server

# Start Redis service
sudo systemctl start redis-server
sudo systemctl enable redis-server
```

#### 6. Configure Environment Variables
```bash
# Copy example environment file
cp .env.example .env

# Edit .env file with your credentials
nano .env
```

**Required Environment Variables:**
```env
# Application Settings
SECRET_KEY=your-super-secret-key-change-this-in-production
DEBUG=False

# MongoDB Settings
MONGODB_URL=mongodb://localhost:27017
MONGODB_DB_NAME=zerodha_integration

# Redis Settings
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=

# Zerodha Settings
ZERODHA_REDIRECT_URL=http://127.0.0.1:8000/callback

# Logging
LOG_LEVEL=INFO
```

#### 7. Run the Application
```bash
# Run with Python
python main.py

# Or run with Uvicorn directly
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at:
- **API**: http://localhost:8000
- **Interactive Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

### Option 2: Docker Setup

#### 1. Clone the Repository
```bash
git clone <repository-url>
cd zerodha-integrations
```

#### 2. Configure Environment Variables
```bash
# Copy example environment file
cp .env.example .env

# Edit .env file with your credentials
nano .env
```

**For Docker, update MongoDB and Redis hosts:**
```env
# MongoDB Settings (use service name from docker-compose)
MONGODB_URL=mongodb://mongodb:27017
MONGODB_DB_NAME=zerodha_integration

# Redis Settings (use service name from docker-compose)
REDIS_HOST=redis
REDIS_PORT=6379
```

#### 3. Build Docker Image
```bash
# Build the Docker image
docker build -t zerodha-integrations:latest .
```

#### 4. Run with Docker

**Option A: Run Application Only (requires external MongoDB and Redis)**
```bash
docker run -d \
  --name zerodha-api \
  -p 8000:8000 \
  --env-file .env \
  zerodha-integrations:latest
```

**Option B: Run with Docker Compose (includes MongoDB and Redis)**

Create a `docker-compose.yml` file:
```yaml
version: '3.8'

services:
  app:
    build: .
    container_name: zerodha-api
    ports:
      - "8000:8000"
    environment:
      - MONGODB_URL=mongodb://mongodb:27017
      - MONGODB_DB_NAME=zerodha_integration
      - REDIS_HOST=redis
      - REDIS_PORT=6379
    env_file:
      - .env
    depends_on:
      - mongodb
      - redis
    restart: unless-stopped
    volumes:
      - ./logs:/app/logs

  mongodb:
    image: mongo:7.0
    container_name: zerodha-mongodb
    ports:
      - "27017:27017"
    volumes:
      - mongodb_data:/data/db
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    container_name: zerodha-redis
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    restart: unless-stopped

volumes:
  mongodb_data:
  redis_data:
```

Then run:
```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop all services
docker-compose down

# Stop and remove volumes
docker-compose down -v
```

#### 5. Access the Application

The API will be available at:
- **API**: http://localhost:8000
- **Interactive Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

---

## 🔑 Zerodha API Setup

### 1. Create Kite Connect App
1. Go to https://developers.kite.trade/
2. Login with your Zerodha credentials
3. Click "Create new app"
4. Fill in the details:
   - **App name**: Your app name
   - **Redirect URL**: `http://127.0.0.1:8000/callback` (or your domain)
   - **Description**: Your app description
5. Save your **API Key** and **API Secret**

### 2. Setup TOTP (Two-Factor Authentication)
1. Login to Kite: https://kite.zerodha.com
2. Go to Settings → Password & Security
3. Enable TOTP (Authenticator app)
4. When scanning QR code, click "Can't scan?" to see the **SECRET KEY**
5. **Save this secret key** - you'll need it for automated login

---

## 📚 API Usage

### 1. Register a New User
```bash
curl -X POST "http://localhost:8000/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "john_doe",
    "password": "SecurePass123!",
    "email": "john@example.com",
    "phone_number": "+919876543210",
    "zerodha_user_id": "AB1234",
    "zerodha_password": "your_zerodha_password",
    "zerodha_totp_secret": "YOUR_TOTP_SECRET",
    "api_key": "your_api_key",
    "api_secret": "your_api_secret"
  }'
```

### 2. Login
```bash
curl -X POST "http://localhost:8000/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "john_doe",
    "password": "SecurePass123!"
  }'
```

### 3. Get Zerodha Login URL
```bash
curl -X GET "http://localhost:8000/auth/zerodha/login-url" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

### 4. Fetch Holdings
```bash
curl -X GET "http://localhost:8000/zerodha/holdings" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

### 5. Fetch Positions
```bash
curl -X GET "http://localhost:8000/zerodha/positions" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

---

## 🐳 Docker Commands Reference

```bash
# Build image
docker build -t zerodha-integrations:latest .

# Run container
docker run -d -p 8000:8000 --env-file .env zerodha-integrations:latest

# View logs
docker logs -f zerodha-api

# Stop container
docker stop zerodha-api

# Remove container
docker rm zerodha-api

# Execute command in container
docker exec -it zerodha-api bash

# Docker Compose commands
docker-compose up -d          # Start services
docker-compose down           # Stop services
docker-compose logs -f        # View logs
docker-compose ps             # List services
docker-compose restart app    # Restart specific service
```

---

## 📁 Project Structure

```
zerodha-integrations/
├── app/
│   ├── api/              # API routes
│   ├── database/         # Database connections
│   ├── models/           # Data models
│   ├── schemas/          # Pydantic schemas
│   ├── services/         # Business logic
│   ├── utils/            # Utility functions
│   └── config.py         # Configuration
├── logs/                 # Application logs
├── main.py              # Application entry point
├── requirements.txt     # Python dependencies
├── Dockerfile           # Docker configuration
├── docker-compose.yml   # Docker Compose configuration
├── .env.example         # Example environment variables
└── README.md           # This file
```

---

## 🔧 Troubleshooting

### MongoDB Connection Issues
```bash
# Check if MongoDB is running
sudo systemctl status mongodb

# Check MongoDB logs
sudo journalctl -u mongodb -f
```

### Redis Connection Issues
```bash
# Check if Redis is running
sudo systemctl status redis-server

# Test Redis connection
redis-cli ping
```

### Docker Issues
```bash
# Check container logs
docker logs zerodha-api

# Check container status
docker ps -a

# Rebuild without cache
docker build --no-cache -t zerodha-integrations:latest .
```

---

## 📄 License

This project is for educational and personal use only. Use at your own risk.

## ⚠️ Disclaimer

This application automates Zerodha login which is NOT officially supported by Zerodha. Use at your own risk. Always ensure you comply with Zerodha's terms of service.

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

---

## 📞 Support

For issues and questions, please open an issue on the repository.

