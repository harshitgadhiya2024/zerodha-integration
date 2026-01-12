"""
Zerodha automated authentication service using Playwright
"""
import asyncio
import logging
import pyotp
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from urllib.parse import urlparse, parse_qs
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout
from kiteconnect import KiteConnect

logger = logging.getLogger(__name__)

# Timeout for browser operations (15 seconds)
TIMEOUT = 15000


class ZerodhaAuthAutomation:
    """Automated Zerodha authentication using Playwright"""
    
    def __init__(
        self,
        user_id: str,
        password: str,
        totp_secret: str,
        api_key: str,
        api_secret: str
    ):
        self.user_id = user_id
        self.password = password
        self.totp_secret = totp_secret
        self.api_key = api_key
        self.api_secret = api_secret
        self.kite = KiteConnect(api_key=api_key)
    
    def generate_totp(self) -> str:
        """Generate TOTP code from secret"""
        totp = pyotp.TOTP(self.totp_secret)
        return totp.now()
    
    async def generate_access_token(self, headless: bool = True) -> Dict[str, Any]:
        """
        Generate Zerodha access token using automated login
        Matches the exact process from checking_new.py

        Args:
            headless: Run browser in headless mode

        Returns:
            Dictionary with access_token and expiry information
        """
        logger.info(f"Starting automated token generation for user {self.user_id}")
        logger.info(f"Headless mode: {headless}")

        async with async_playwright() as p:
            browser = None
            try:
                # Launch browser with same args as checking_new.py
                logger.info("🚀 Launching browser...")
                browser = await p.chromium.launch(
                    headless=headless,
                    args=[
                        '--no-sandbox',
                        '--disable-setuid-sandbox',
                        '--disable-blink-features=AutomationControlled'
                    ]
                )

                # Create context with viewport and user agent
                context = await browser.new_context(
                    viewport={'width': 1920, 'height': 1080},
                    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                )
                page = await context.new_page()

                # Enable console logging (for debugging)
                page.on("console", lambda msg: logger.debug(f"Browser console: {msg.text}"))

                try:
                    # Get login URL
                    login_url = self.kite.login_url()
                    logger.info("📄 Opening login page...")

                    await page.goto(login_url, wait_until='networkidle', timeout=TIMEOUT)
                    await asyncio.sleep(1)

                    # Step 1: Enter User ID
                    logger.info("✍️  Entering user ID...")
                    await page.wait_for_selector('#userid', timeout=TIMEOUT)
                    await page.fill('#userid', self.user_id)

                    # Step 2: Enter Password
                    logger.info("🔒 Entering password...")
                    await page.fill('#password', self.password)

                    # Step 3: Click Login
                    logger.info("👆 Clicking login button...")
                    await page.click('button[type="submit"]')
                    logger.info("Login done")

                    # Wait for TOTP page
                    logger.info("⏳ Waiting for TOTP page...")
                    await page.wait_for_selector('#userid', timeout=TIMEOUT)
                    await asyncio.sleep(1)

                    # Step 4: Generate and Enter TOTP
                    totp_code = self.generate_totp()
                    logger.info(f"🔐 Generated TOTP: {totp_code}")

                    await page.fill('#userid', totp_code)

                    # Step 5: Submit TOTP (commented out in checking_new.py)
                    logger.info("👆 Submitting TOTP...")
                    # await page.click('button[type="submit"]')

                    # Step 6: Wait for redirect with request_token
                    logger.info("⏳ Waiting for redirect...")

                    # Wait 5 seconds for redirect (same as checking_new.py)
                    await asyncio.sleep(5)

                    current_url = page.url
                    logger.info(f"✅ Redirected to: {current_url[:80]}...")

                    # Extract request token from URL
                    parsed_url = urlparse(current_url)
                    params = parse_qs(parsed_url.query)

                    if 'request_token' not in params:
                        logger.error("❌ Could not find request_token in URL")
                        logger.error(f"Full URL: {current_url}")
                        raise Exception("Could not find request_token in URL")

                    request_token = params['request_token'][0]
                    logger.info(f"🎟️  Request Token: {request_token[:20]}...")

                    # Step 7: Generate access token
                    logger.info("🔑 Generating access token...")
                    data = self.kite.generate_session(request_token, api_secret=self.api_secret)
                    access_token = data["access_token"]

                    logger.info("✅ Access token generated successfully!")
                    logger.info(f"🎟️  Access Token: {access_token[:30]}...")

                    # Calculate expiry (Zerodha tokens expire at 6 AM next day)
                    now = datetime.utcnow()
                    # Set expiry to 6 AM IST next day (12:30 AM UTC next day)
                    next_day = now + timedelta(days=1)
                    expiry = next_day.replace(hour=0, minute=30, second=0, microsecond=0)

                    result = {
                        "access_token": access_token,
                        "user_id": data.get("user_id"),
                        "user_name": data.get("user_name"),
                        "email": data.get("email"),
                        "generated_at": now,
                        "expires_at": expiry,
                        "request_token": request_token
                    }

                    logger.info(f"Successfully generated access token for {self.user_id}")
                    return result

                except PlaywrightTimeout as e:
                    logger.error(f"❌ Timeout error: {e}")
                    raise Exception(f"Timeout during automation: {str(e)}")

                except Exception as e:
                    logger.error(f"❌ Error during login: {e}")
                    raise Exception(f"Failed to generate token: {str(e)}")

            except Exception as e:
                logger.error(f"❌ Fatal error: {e}")
                raise Exception(f"Failed to generate token: {str(e)}")

            finally:
                # Close browser
                if browser:
                    await browser.close()
                    logger.info("Browser closed")
    
    @staticmethod
    def is_token_valid(generated_at: Optional[datetime], expires_at: Optional[datetime]) -> bool:
        """
        Check if token is still valid
        
        Args:
            generated_at: Token generation timestamp
            expires_at: Token expiration timestamp
            
        Returns:
            True if token is valid, False otherwise
        """
        if not generated_at or not expires_at:
            return False
        
        now = datetime.utcnow()
        
        # Token is valid if current time is before expiry
        # Add 5 minute buffer before expiry
        buffer = timedelta(minutes=5)
        return now < (expires_at - buffer)
    
    @staticmethod
    async def validate_token_with_api(kite: KiteConnect) -> bool:
        """
        Validate token by making a test API call
        
        Args:
            kite: KiteConnect instance with access token set
            
        Returns:
            True if token is valid, False otherwise
        """
        try:
            # Try to fetch profile as a test
            kite.profile()
            return True
        except Exception as e:
            logger.warning(f"Token validation failed: {e}")
            return False

