"""
Authentication API endpoints
"""
import logging
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.schemas.user import (
    UserRegisterRequest,
    UserLoginRequest,
    UserResponse,
    TokenResponse,
    ZerodhaAuthCallbackRequest
)
from app.models.user import UserInDB
from app.database.mongodb import get_database
from app.utils.security import (
    hash_password,
    verify_password,
    create_access_token,
    generate_user_id
)
from app.utils.dependencies import get_current_active_user
from app.services.zerodha_service import ZerodhaService
from app.services.token_manager import TokenManager

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserRegisterRequest,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Register a new user
    
    - **username**: Unique username for login
    - **password**: Password (min 8 characters)
    - **email**: User email address
    - **phone_number**: User phone number
    - **api_key**: Zerodha API key
    - **api_secret**: Zerodha API secret
    """
    logger.info(f"Registration attempt for username: {user_data.username}")
    
    # Check if username already exists
    existing_user = await db.users.find_one({"username": user_data.username})
    if existing_user:
        logger.warning(f"Registration failed: Username {user_data.username} already exists")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered"
        )
    
    # Check if email already exists
    existing_email = await db.users.find_one({"email": user_data.email})
    if existing_email:
        logger.warning(f"Registration failed: Email {user_data.email} already exists")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Generate user ID
    user_id = generate_user_id()

    # Hash password
    hashed_password = hash_password(user_data.password)

    # Create user document
    user_doc = UserInDB(
        user_id=user_id,
        username=user_data.username,
        email=user_data.email,
        phone_number=user_data.phone_number,
        hashed_password=hashed_password,
        zerodha_user_id=user_data.zerodha_user_id,
        zerodha_password=user_data.zerodha_password,  # TODO: Encrypt in production
        zerodha_totp_secret=user_data.zerodha_totp_secret,
        zerodha_api_key=user_data.api_key,
        zerodha_api_secret=user_data.api_secret,
        is_active=True,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )

    # Insert user into database
    try:
        await db.users.insert_one(user_doc.model_dump(by_alias=True, exclude={"id"}))
        logger.info(f"User registered successfully: {user_id}")
    except Exception as e:
        logger.error(f"Failed to register user: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to register user"
        )

    # Start background token generation
    from app.services.token_manager import TokenManager
    TokenManager.start_background_task(user_doc, db)
    logger.info(f"Started background token generation for user {user_id}")

    # Create access token
    access_token = create_access_token(data={"sub": user_id})
    
    # Prepare user response
    user_response = UserResponse(
        user_id=user_doc.user_id,
        username=user_doc.username,
        email=user_doc.email,
        phone_number=user_doc.phone_number,
        is_active=user_doc.is_active,
        created_at=user_doc.created_at,
        last_login=None
    )
    
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=user_response
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    credentials: UserLoginRequest,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Login with username and password
    
    - **username**: Username
    - **password**: Password
    """
    logger.info(f"Login attempt for username: {credentials.username}")
    
    # Find user by username
    user_dict = await db.users.find_one({"username": credentials.username})
    if not user_dict:
        logger.warning(f"Login failed: User {credentials.username} not found")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )
    
    user = UserInDB(**user_dict)
    
    # Verify password
    if not verify_password(credentials.password, user.hashed_password):
        logger.warning(f"Login failed: Invalid password for user {credentials.username}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )
    
    # Check if user is active
    if not user.is_active:
        logger.warning(f"Login failed: User {credentials.username} is inactive")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive"
        )
    
    # Update last login
    await db.users.update_one(
        {"user_id": user.user_id},
        {"$set": {"last_login": datetime.utcnow()}}
    )
    
    # Create access token
    access_token = create_access_token(data={"sub": user.user_id})

    logger.info(f"User logged in successfully: {user.user_id}")

    # Prepare user response
    user_response = UserResponse(
        user_id=user.user_id,
        username=user.username,
        email=user.email,
        phone_number=user.phone_number,
        is_active=user.is_active,
        created_at=user.created_at,
        last_login=datetime.utcnow()
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=user_response
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: UserInDB = Depends(get_current_active_user)
):
    """
    Get current authenticated user information
    """
    return UserResponse(
        user_id=current_user.user_id,
        username=current_user.username,
        email=current_user.email,
        phone_number=current_user.phone_number,
        is_active=current_user.is_active,
        created_at=current_user.created_at,
        last_login=current_user.last_login
    )


@router.post("/zerodha/callback")
async def zerodha_callback(
    callback_data: ZerodhaAuthCallbackRequest,
    current_user: UserInDB = Depends(get_current_active_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Handle Zerodha authentication callback

    - **request_token**: Request token from Zerodha redirect
    """
    logger.info(f"Zerodha callback for user: {current_user.user_id}")

    try:
        # Initialize Zerodha service
        zerodha_service = ZerodhaService(current_user)

        # Generate session and get access token
        session_data = await zerodha_service.generate_session(callback_data.request_token)

        # Update user with access token
        await db.users.update_one(
            {"user_id": current_user.user_id},
            {
                "$set": {
                    "zerodha_access_token": session_data["access_token"],
                    "zerodha_request_token": callback_data.request_token,
                    "updated_at": datetime.utcnow()
                }
            }
        )

        logger.info(f"Zerodha access token saved for user: {current_user.user_id}")

        return {
            "message": "Zerodha authentication successful",
            "user_id": session_data.get("user_id"),
            "user_name": session_data.get("user_name")
        }

    except Exception as e:
        logger.error(f"Zerodha callback failed for user {current_user.user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to authenticate with Zerodha: {str(e)}"
        )


@router.post("/zerodha/refresh-token")
async def refresh_zerodha_token(
    current_user: UserInDB = Depends(get_current_active_user),
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """
    Manually refresh Zerodha access token

    This endpoint triggers immediate token generation using automated login.
    Normally, tokens are refreshed automatically when needed.
    """
    logger.info(f"Manual token refresh requested for user {current_user.user_id}")

    try:
        # Ensure user has required credentials
        if not all([
            current_user.zerodha_user_id,
            current_user.zerodha_password,
            current_user.zerodha_totp_secret,
            current_user.zerodha_api_key,
            current_user.zerodha_api_secret
        ]):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing Zerodha credentials. Please re-register with complete credentials."
            )

        # Generate new token
        updated_user = await TokenManager.ensure_valid_token(current_user, db)

        logger.info(f"Token refreshed successfully for user {current_user.user_id}")

        return {
            "message": "Token refreshed successfully",
            "token_generated_at": updated_user.zerodha_token_generated_at,
            "token_expires_at": updated_user.zerodha_token_expires_at
        }

    except Exception as e:
        logger.error(f"Failed to refresh token for user {current_user.user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to refresh token: {str(e)}"
        )


@router.get("/zerodha/token-status")
async def get_zerodha_token_status(
    current_user: UserInDB = Depends(get_current_active_user)
):
    """
    Get current Zerodha token status

    Returns information about the current token validity
    """
    from app.services.zerodha_auth_automation import ZerodhaAuthAutomation

    is_valid = ZerodhaAuthAutomation.is_token_valid(
        current_user.zerodha_token_generated_at,
        current_user.zerodha_token_expires_at
    )

    return {
        "has_token": bool(current_user.zerodha_access_token),
        "is_valid": is_valid,
        "generated_at": current_user.zerodha_token_generated_at,
        "expires_at": current_user.zerodha_token_expires_at,
        "has_credentials": all([
            current_user.zerodha_user_id,
            current_user.zerodha_password,
            current_user.zerodha_totp_secret
        ])
    }


@router.get("/zerodha/login-url")
async def get_zerodha_login_url(
    current_user: UserInDB = Depends(get_current_active_user)
):
    """
    Get Zerodha login URL for authentication (Legacy - for manual flow)
    """
    zerodha_service = ZerodhaService(current_user)
    login_url = zerodha_service.get_login_url()

    return {
        "login_url": login_url,
        "message": "Visit this URL to authenticate with Zerodha"
    }
