"""
Zerodha Kite Connect - Automated Login with Playwright (Headless)
==================================================================

⚠️ DISCLAIMER:
This script automates the login process which is NOT officially supported by Zerodha.
Use at your own risk. This is for educational purposes and personal use only.

WHY PLAYWRIGHT?
---------------
✅ Better headless mode support than Selenium
✅ Faster and more reliable
✅ Less likely to be detected as automation
✅ Cleaner, more modern API
✅ Built-in waiting and error handling

INSTALLATION:
-------------
pip install kiteconnect playwright pyotp

# Install browser binaries (one-time setup)
playwright install chromium

SETUP TOTP:
-----------
1. Go to kite.zerodha.com → Settings → Password & Security
2. Enable TOTP (Authenticator app)
3. When scanning QR code, click "Can't scan?" to see the SECRET KEY
4. SAVE THIS SECRET KEY - you'll need it below!

"""

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
from kiteconnect import KiteConnect
from urllib.parse import urlparse, parse_qs
import pyotp
import json
from datetime import date, datetime
import time

# ============= CONFIGURATION =============
# Your Zerodha credentials
ZERODHA_USER_ID = "HIN031"  # e.g., "AB1234"
ZERODHA_PASSWORD = "Har@#0401"
TOTP_SECRET = "RDUJLRFNEPWBCTFYBTBA4MS2ZZUJGRLJ"  # From TOTP setup

# Your Kite Connect API credentials
API_KEY = "6izdl6ie2yb5ki6b"
API_SECRET = "y1cwe0yp1g05u1caneuejpkn36sh8l20"

# Token storage
TOKEN_FILE = "access_token.json"

# Browser settings
HEADLESS = False  # Set to False to see the browser (for debugging)
TIMEOUT = 15000000  # 15 seconds timeout
# =========================================


class ZerodhaPlaywrightLogin:
    def __init__(self, user_id, password, totp_secret, api_key, api_secret):
        self.user_id = user_id
        self.password = password
        self.totp_secret = totp_secret
        self.api_key = api_key
        self.api_secret = api_secret
        self.kite = KiteConnect(api_key=api_key)
        
    def generate_totp(self):
        """Generate current TOTP code"""
        totp = pyotp.TOTP(self.totp_secret)
        return totp.now()
    
    def automate_login(self, headless=True):
        """Automate the complete login process using Playwright"""
        
        print("\n" + "="*60)
        print("Starting automated login with Playwright...")
        print(f"Headless mode: {headless}")
        print("="*60 + "\n")
        
        try:
            with sync_playwright() as p:
                # Launch browser
                print("🚀 Launching browser...")
                browser = p.chromium.launch(
                    headless=headless,
                    args=[
                        '--no-sandbox',
                        '--disable-setuid-sandbox',
                        '--disable-blink-features=AutomationControlled'
                    ]
                )
                
                # Create new page
                context = browser.new_context(
                    viewport={'width': 1920, 'height': 1080},
                    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                )
                page = context.new_page()
                
                # Enable console logging (for debugging)
                page.on("console", lambda msg: print(f"Browser console: {msg.text}"))
                
                try:
                    # Get login URL
                    login_url = self.kite.login_url()
                    print(f"📄 Opening login page...")
                    
                    page.goto(login_url, wait_until='networkidle', timeout=TIMEOUT)
                    time.sleep(1)
                    
                    # Step 1: Enter User ID
                    print("✍️  Entering user ID...")
                    page.wait_for_selector('#userid', timeout=TIMEOUT)
                    page.fill('#userid', self.user_id)
                    
                    # Step 2: Enter Password
                    print("🔒 Entering password...")
                    page.fill('#password', self.password)
                    
                    # Take screenshot before login (for debugging)
                    if not headless:
                        page.screenshot(path='before_login.png')
                    
                    # Step 3: Click Login
                    print("👆 Clicking login button...")
                    page.click('button[type="submit"]')
                    print("login done")
                    
                    # Wait for TOTP page
                    print("⏳ Waiting for TOTP page...")
                    page.wait_for_selector('#userid', timeout=TIMEOUT)
                    time.sleep(1)
                    
                    # Step 4: Generate and Enter TOTP
                    totp_code = self.generate_totp()
                    print(f"🔐 Generated TOTP: {totp_code}")
                    
                    page.fill('#userid', totp_code)
                    
                    # Take screenshot before TOTP submit (for debugging)
                    if not headless:
                        page.screenshot(path='before_totp_submit.png')
                    
                    # Step 5: Click Continue
                    print("👆 Submitting TOTP...")
                    # page.click('button[type="submit"]')
                    # time.sleep(100000)
                    
                    
                    # Step 6: Wait for redirect with request_token
                    print("⏳ Waiting for redirect...")
                    
                    # Wait for URL to contain request_token or status=success
                    # try:
                    #     page.wait_for_url('**request_token=**', timeout=TIMEOUT)
                    # except PlaywrightTimeout:
                    #     # Alternative: check if URL contains status=success
                    #     page.wait_for_url('**status=success**', timeout=TIMEOUT)
                    # except Exception as e:
                    #     print(f"❌ Error waiting for redirect: {e}")
                    #     page.screenshot(path='redirect_error.png')
                    #     return None
                    
                    # time.sleep(2)  # Extra wait for URL to fully load
                    
                    # Take final screenshot (for debugging)
                    time.sleep(5)
                    page.screenshot(path='after_redirect.png')
                    current_url = page.url
                    print(f"✅ Redirected to: {current_url[:80]}...")
                    
                    # Extract request token from URL
                    parsed_url = urlparse(current_url)
                    params = parse_qs(parsed_url.query)
                    
                    if 'request_token' not in params:
                        print("❌ Could not find request_token in URL")
                        print(f"Full URL: {current_url}")
                        page.screenshot(path='error_no_token.png')
                        return None
                    
                    request_token = params['request_token'][0]
                    print(f"🎟️  Request Token: {request_token[:20]}...")
                    
                    # Step 7: Generate access token
                    print("🔑 Generating access token...")
                    data = self.kite.generate_session(request_token, api_secret=self.api_secret)
                    access_token = data["access_token"]
                    
                    print("✅ Access token generated successfully!")
                    print(f"🎟️  Access Token: {access_token[:30]}...")
                    
                    return access_token
                    
                except PlaywrightTimeout as e:
                    print(f"❌ Timeout error: {e}")
                    page.screenshot(path='timeout_error.png')
                    print("Screenshot saved as timeout_error.png")
                    return None
                    
                except Exception as e:
                    print(f"❌ Error during login: {e}")
                    page.screenshot(path='login_error.png')
                    print("Screenshot saved as login_error.png")
                    return None
                    
                finally:
                    # Close browser
                    browser.close()
                    
        except Exception as e:
            print(f"❌ Fatal error: {e}")
            return None
    
    def save_token(self, access_token):
        """Save access token with date and time"""
        token_data = {
            'access_token': access_token,
            'date': str(date.today()),
            'timestamp': datetime.now().isoformat()
        }
        with open(TOKEN_FILE, 'w') as f:
            json.dump(token_data, f, indent=2)
        print(f"💾 Token saved to {TOKEN_FILE}")
    
    def load_token(self):
        """Load access token if it's from today"""
        try:
            with open(TOKEN_FILE, 'r') as f:
                token_data = json.load(f)
            
            # Check if token is from today
            if token_data['date'] == str(date.today()):
                print(f"✅ Found valid token from today (generated at {token_data['timestamp']})")
                return token_data['access_token']
            else:
                print(f"❌ Token expired (from {token_data['date']})")
                return None
        except FileNotFoundError:
            print("ℹ️  No saved token found")
            return None
        except Exception as e:
            print(f"⚠️  Error loading token: {e}")
            return None
    
    def get_access_token(self, force_new=False, headless=True):
        """Get access token - either load existing or generate new"""
        
        if not force_new:
            # Try to load existing token
            token = self.load_token()
            if token:
                return token
        
        print("\n" + "="*60)
        print("GENERATING NEW ACCESS TOKEN")
        print("="*60)
        
        # Automate login with Playwright
        access_token = self.automate_login(headless=headless)
        
        if access_token:
            self.save_token(access_token)
            return access_token
        else:
            return None


def test_token(api_key, access_token):
    """Test the access token by fetching profile"""
    print("\n" + "="*60)
    print("TESTING TOKEN - Fetching Profile")
    print("="*60 + "\n")
    
    try:
        kite = KiteConnect(api_key=api_key)
        kite.set_access_token(access_token)
        profile = kite.profile()
        
        print("✅ Token is valid!")
        print(f"👤 Name: {profile['user_name']}")
        print(f"🆔 User ID: {profile['user_id']}")
        print(f"📧 Email: {profile['email']}")
        print(f"🏢 Broker: {profile['broker']}")
        
        return True
    except Exception as e:
        print(f"❌ Error testing token: {e}")
        return False


def main():
    """Main function"""
    
    print("\n" + "="*60)
    print(" ZERODHA AUTOMATED LOGIN WITH PLAYWRIGHT ".center(60, "="))
    print("="*60 + "\n")
    
    # Validate configuration
    if (ZERODHA_USER_ID == "your_zerodha_user_id" or 
        TOTP_SECRET == "your_totp_secret_key" or
        API_KEY == "your_api_key"):
        print("❌ ERROR: Please configure your credentials first!\n")
        print("Required steps:")
        print("1. Enable TOTP on Zerodha (Settings → Password & Security)")
        print("2. Save your TOTP secret key when setting it up")
        print("3. Get API key and secret from developers.kite.trade")
        print("4. Update the CONFIGURATION section in this script\n")
        return
    
    # Initialize auto-login
    auto_login = ZerodhaPlaywrightLogin(
        user_id=ZERODHA_USER_ID,
        password=ZERODHA_PASSWORD,
        totp_secret=TOTP_SECRET,
        api_key=API_KEY,
        api_secret=API_SECRET
    )
    
    # Get access token (will use saved token if available from today)
    print("Checking for existing token...")
    access_token = auto_login.get_access_token(force_new=False, headless=HEADLESS)
    
    if not access_token:
        print("\n❌ Failed to get access token")
        print("\nTroubleshooting:")
        print("1. Check if credentials are correct")
        print("2. Verify TOTP secret is valid")
        print("3. Set HEADLESS=False to see what's happening")
        print("4. Check error screenshots: login_error.png or timeout_error.png")
        return
    
    # Test the token
    if test_token(API_KEY, access_token):
        print("\n" + "="*60)
        print("✅ SUCCESS! Token is ready to use")
        print("="*60 + "\n")
        print("You can now use this token in your trading scripts:")
        print(f"""
from kiteconnect import KiteConnect

kite = KiteConnect(api_key='{API_KEY}')
kite.set_access_token('{access_token[:30]}...')

# Use API
holdings = kite.holdings()
positions = kite.positions()
        """)
    else:
        print("\n⚠️  Token generated but validation failed")
        print("Token might be valid but there could be connectivity issues")


if __name__ == "__main__":
    main()