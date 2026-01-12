"""
Main FastAPI application for Zerodha Multi-User Integration
"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from app.config import settings
from app.database.mongodb import connect_to_mongodb, close_mongodb_connection
from app.database.redis_client import connect_to_redis, close_redis_connection
from app.utils.logger import setup_logging
from app.api import auth_router, zerodha_router

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager for startup and shutdown events
    """
    # Startup
    logger.info("Starting application...")
    
    try:
        # Connect to MongoDB
        await connect_to_mongodb()
        
        # Connect to Redis
        await connect_to_redis()
        
        logger.info("Application started successfully")
        
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down application...")
    
    try:
        # Close MongoDB connection
        await close_mongodb_connection()
        
        # Close Redis connection
        await close_redis_connection()
        
        logger.info("Application shutdown complete")
        
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
    Multi-user Zerodha Integration API
    
    This API provides endpoints to:
    - Register and authenticate users
    - Connect to Zerodha Kite API
    - Fetch holdings, positions, funds, and other portfolio data
    - Support multiple users with individual Zerodha accounts
    
    ## Authentication
    
    1. Register a new user with `/auth/register`
    2. Login with `/auth/login` to get JWT token
    3. Use the token in Authorization header: `Bearer <token>`
    4. Get Zerodha login URL from `/auth/zerodha/login-url`
    5. Complete Zerodha authentication and submit request token to `/auth/zerodha/callback`
    
    ## Features
    
    - JWT-based authentication
    - MongoDB for user data storage
    - Redis for caching Zerodha API responses
    - Comprehensive logging
    - Multi-user support
    """,
    lifespan=lifespan,
    debug=settings.DEBUG
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Handle validation errors
    """
    logger.warning(f"Validation error: {exc.errors()}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": exc.errors(),
            "message": "Validation error"
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """
    Handle general exceptions
    """
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "Internal server error",
            "message": str(exc) if settings.DEBUG else "An error occurred"
        }
    )


# Include routers
app.include_router(auth_router)
app.include_router(zerodha_router)


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """
    Root endpoint - API information
    """
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs",
        "redoc": "/redoc"
    }


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint
    """
    return {
        "status": "healthy",
        "version": settings.APP_VERSION
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )

