"""
Zerodha Kite Connect - Portfolio & Holdings Viewer
==================================================

SETUP INSTRUCTIONS:
------------------

Step 1: Create Kite Connect App
1. Go to https://developers.kite.trade/
2. Click "Sign up" or "Login" with your Zerodha credentials
3. After login, click "Create new app"
4. Fill in the details:
   - App name: MyPortfolio (or any name you want)
   - Redirect URL: http://127.0.0.1:5000/
   - Description: Personal portfolio viewer
5. Click "Create"
6. You'll get your API Key and API Secret - SAVE THESE!

Step 2: Install Required Library
Run this command in your terminal:
pip install kiteconnect

Step 3: Configure This Script
Replace the placeholders below with your actual API credentials

Step 4: Run the Script
- First run will open browser for login
- Copy the full URL from browser after login
- Paste it when prompted
- Access token will be generated and saved

"""

from kiteconnect import KiteConnect
import logging
import os
from datetime import datetime

# ============= CONFIGURATION =============
# Replace these with your actual credentials from Kite Connect Developer Portal
API_KEY = "6izdl6ie2yb5ki6b"
API_SECRET = "y1cwe0yp1g05u1caneuejpkn36sh8l20"

# File to save access token (so you don't need to login every time)
TOKEN_FILE = "access_token.txt"

# =========================================

# Enable logging (optional - helps with debugging)
logging.basicConfig(level=logging.INFO)


class ZerodhaPortfolio:
    def __init__(self, api_key, api_secret):
        self.kite = KiteConnect(api_key=api_key)
        self.api_secret = api_secret
        self.access_token = None

    def authenticate(self):
        """Handle authentication - either load existing token or generate new one"""

        # Try to load existing access token
        if os.path.exists(TOKEN_FILE):
            with open(TOKEN_FILE, 'r') as f:
                self.access_token = f.read().strip()
                self.kite.set_access_token(self.access_token)
                print("✓ Loaded existing access token")
                return True

        # If no token exists, generate new one
        print("\n" + "=" * 60)
        print("FIRST TIME AUTHENTICATION")
        print("=" * 60)
        print("\n1. A browser window will open")
        print("2. Login with your Zerodha credentials")
        print("3. After login, copy the ENTIRE URL from browser")
        print("4. Paste it here when prompted\n")

        # Generate login URL
        login_url = self.kite.login_url()
        print(f"Login URL: {login_url}\n")
        print("Opening browser...")

        # Try to open browser automatically
        import webbrowser
        webbrowser.open(login_url)

        # Get the request token from redirect URL
        redirect_url = input("\nPaste the redirect URL here: ").strip()

        # Extract request token from URL
        import urllib.parse as urlparse
        parsed = urlparse.urlparse(redirect_url)
        request_token = urlparse.parse_qs(parsed.query)['request_token'][0]

        # Generate access token
        data = self.kite.generate_session(request_token, api_secret=self.api_secret)
        self.access_token = data["access_token"]
        self.kite.set_access_token(self.access_token)

        # Save token for future use
        with open(TOKEN_FILE, 'w') as f:
            f.write(self.access_token)

        print("\n✓ Authentication successful!")
        print("✓ Access token saved for future use\n")
        return True

    def get_profile(self):
        """Get user profile information"""
        try:
            profile = self.kite.profile()
            return profile
        except Exception as e:
            print(f"Error fetching profile: {e}")
            return None

    def get_holdings(self):
        """Get current holdings"""
        try:
            holdings = self.kite.holdings()
            return holdings
        except Exception as e:
            print(f"Error fetching holdings: {e}")
            return None

    def get_positions(self):
        """Get current positions (intraday + overnight)"""
        try:
            positions = self.kite.positions()
            return positions
        except Exception as e:
            print(f"Error fetching positions: {e}")
            return None

    def get_funds(self):
        """Get account funds/margins"""
        try:
            margins = self.kite.margins()
            return margins
        except Exception as e:
            print(f"Error fetching funds: {e}")
            return None

    def display_portfolio(self):
        """Display complete portfolio information"""

        print("\n" + "=" * 80)
        print(" ZERODHA PORTFOLIO SUMMARY ".center(80, "="))
        print("=" * 80 + "\n")

        # Profile Information
        print("📊 PROFILE INFORMATION")
        print("-" * 80)
        profile = self.get_profile()
        if profile:
            print(f"Name: {profile.get('user_name', 'N/A')}")
            print(f"User ID: {profile.get('user_id', 'N/A')}")
            print(f"Email: {profile.get('email', 'N/A')}")
            print(f"Broker: {profile.get('broker', 'N/A')}")
        print()

        # Holdings
        print("💼 HOLDINGS (Long-term investments)")
        print("-" * 80)
        holdings = self.get_holdings()
        if holdings:
            total_investment = 0
            total_current = 0

            for holding in holdings:
                quantity = holding['quantity']
                avg_price = holding['average_price']
                last_price = holding['last_price']
                invested = quantity * avg_price
                current = quantity * last_price
                pnl = current - invested
                pnl_percent = (pnl / invested * 100) if invested > 0 else 0

                total_investment += invested
                total_current += current

                print(f"\n{holding['tradingsymbol']:15} | Qty: {quantity:6.0f}")
                print(f"  Avg Price: ₹{avg_price:10.2f} | Last Price: ₹{last_price:10.2f}")
                print(f"  Invested:  ₹{invested:10.2f} | Current:    ₹{current:10.2f}")
                print(f"  P&L:       ₹{pnl:10.2f} ({pnl_percent:+.2f}%)")

            total_pnl = total_current - total_investment
            total_pnl_percent = (total_pnl / total_investment * 100) if total_investment > 0 else 0

            print("\n" + "-" * 80)
            print(f"TOTAL INVESTED:  ₹{total_investment:,.2f}")
            print(f"CURRENT VALUE:   ₹{total_current:,.2f}")
            print(f"TOTAL P&L:       ₹{total_pnl:+,.2f} ({total_pnl_percent:+.2f}%)")
        else:
            print("No holdings found")
        print()

        # Positions
        print("📈 POSITIONS (Today's trades)")
        print("-" * 80)
        positions = self.get_positions()
        if positions:
            net_positions = positions.get('net', [])
            if net_positions:
                for pos in net_positions:
                    if pos['quantity'] != 0:  # Only show non-zero positions
                        print(f"\n{pos['tradingsymbol']:15} | Qty: {pos['quantity']:6.0f}")
                        print(f"  Avg Price: ₹{pos['average_price']:10.2f} | Last Price: ₹{pos['last_price']:10.2f}")
                        print(f"  P&L:       ₹{pos['pnl']:+10.2f}")
            else:
                print("No open positions")
        else:
            print("No positions found")
        print()

        # Funds/Margins
        print("💰 FUNDS & MARGINS")
        print("-" * 80)
        funds = self.get_funds()
        if funds and 'equity' in funds:
            equity = funds['equity']
            print(f"Available Cash:     ₹{equity.get('available', {}).get('cash', 0):,.2f}")
            print(f"Available Margin:   ₹{equity.get('available', {}).get('live_balance', 0):,.2f}")
            print(f"Used Margin:        ₹{equity.get('utilised', {}).get('debits', 0):,.2f}")
        print()

        print("=" * 80)
        print(f"Report generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 80 + "\n")


def main():
    """Main function to run the portfolio viewer"""

    # Check if API credentials are configured
    if API_KEY == "your_api_key_here" or API_SECRET == "your_api_secret_here":
        print("\n" + "!" * 60)
        print("ERROR: Please configure your API credentials first!")
        print("!" * 60)
        print("\nSteps:")
        print("1. Go to https://developers.kite.trade/")
        print("2. Create a new app")
        print("3. Copy your API Key and API Secret")
        print("4. Replace the placeholders in this script")
        print("\nAPI_KEY = 'your_api_key_here'")
        print("API_SECRET = 'your_api_secret_here'\n")
        return

    # Initialize portfolio viewer
    portfolio = ZerodhaPortfolio(API_KEY, API_SECRET)

    # Authenticate
    try:
        portfolio.authenticate()
    except Exception as e:
        print(f"\n❌ Authentication failed: {e}")
        print("\nTroubleshooting:")
        print("1. Check if API Key and Secret are correct")
        print("2. Make sure redirect URL is: http://127.0.0.1:5000/")
        print("3. Delete 'access_token.txt' and try again")
        return

    # Display portfolio
    try:
        portfolio.display_portfolio()
    except Exception as e:
        print(f"\n❌ Error displaying portfolio: {e}")
        print("\nNote: Access token might have expired.")
        print("Delete 'access_token.txt' and run the script again.")

        # If token expired, delete it
        if os.path.exists(TOKEN_FILE):
            os.remove(TOKEN_FILE)
            print("✓ Token file deleted. Please run the script again.")


if __name__ == "__main__":
    main()