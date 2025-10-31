#!/usr/bin/env python3
"""
Standalone authentication setup script for mcp-gsuite-enhanced.
Run this script to authenticate your Google account before using the MCP server.
"""

import sys
import os
import logging
import subprocess
import webbrowser
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

# Add src directory to Python path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from mcp_gsuite import gauth

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger("mcp-gsuite-auth")


class AuthCallbackHandler(BaseHTTPRequestHandler):
    """HTTP handler for OAuth2 callback."""

    def log_message(self, format, *args):
        """Suppress default HTTP server logging."""
        pass

    def do_GET(self):
        """Handle OAuth2 callback request."""
        url = urlparse(self.path)

        # OAuth callback should come to /code with query params
        if not url.path.startswith('/code'):
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"Not found - OAuth callback expects /code path")
            return

        query = parse_qs(url.query)

        # Check for authorization code
        if "code" not in query:
            error = query.get('error', ['Unknown error'])[0]
            logger.error(f"Authorization failed: {error}")

            self.send_response(400)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(f"""
                <html>
                <body style="font-family: Arial; padding: 50px; text-align: center;">
                    <h1 style="color: red;">Authentication Failed</h1>
                    <p>Error: {error}</p>
                    <p>You can close this window and try again.</p>
                </body>
                </html>
            """.encode('utf-8'))

            self.server.auth_success = False
            self._shutdown_server()
            return

        # Success - exchange code for credentials
        try:
            code = query["code"][0]
            state = query.get("state", [None])[0]

            logger.info("Authorization code received, exchanging for credentials...")
            credentials = gauth.get_credentials(authorization_code=code, state=state)

            logger.info(f"✓ Authentication successful!")

            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write("""
                <html>
                <body style="font-family: Arial; padding: 50px; text-align: center;">
                    <h1 style="color: green;">✓ Authentication Successful!</h1>
                    <p>Your Google account has been authenticated.</p>
                    <p><strong>You can close this window now.</strong></p>
                </body>
                </html>
            """.encode('utf-8'))

            self.server.auth_success = True

        except Exception as e:
            logger.error(f"Failed to exchange authorization code: {e}")

            self.send_response(500)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(f"""
                <html>
                <body style="font-family: Arial; padding: 50px; text-align: center;">
                    <h1 style="color: red;">Authentication Error</h1>
                    <p>Failed to complete authentication: {str(e)}</p>
                    <p>You can close this window and try again.</p>
                </body>
                </html>
            """.encode('utf-8'))

            self.server.auth_success = False

        # Shutdown server after handling request
        self._shutdown_server()

    def _shutdown_server(self):
        """Shutdown the HTTP server in a separate thread."""
        def shutdown():
            self.server.shutdown()
        threading.Thread(target=shutdown, daemon=True).start()


def main():
    """Main authentication flow."""
    if len(sys.argv) != 2:
        print("Usage: python scripts/auth_setup.py <email@example.com>")
        print("\nAuthenticate a Google account for use with mcp-gsuite-enhanced.")
        print("\nExample:")
        print("  python scripts/auth_setup.py john@gmail.com")
        sys.exit(1)

    user_id = sys.argv[1]

    # Validate user exists in accounts
    try:
        accounts = gauth.get_account_info()
    except FileNotFoundError:
        logger.error("No .accounts.json file found!")
        logger.info("Create .accounts.json with your Google account(s):")
        logger.info("""
{
  "accounts": [
    {
      "email": "your-email@gmail.com",
      "account_type": "personal",
      "extra_info": "Main personal account"
    }
  ]
}
        """)
        sys.exit(1)

    if len(accounts) == 0:
        logger.error("No accounts specified in .accounts.json")
        sys.exit(1)

    if user_id not in [a.email for a in accounts]:
        logger.error(f"Account '{user_id}' not found in .accounts.json")
        logger.info(f"Available accounts: {', '.join([a.email for a in accounts])}")
        sys.exit(1)

    # Check if already authenticated
    credentials = gauth.get_stored_credentials(user_id=user_id)
    if credentials and not credentials.expired:
        logger.info(f"✓ Account '{user_id}' is already authenticated!")
        logger.info("Delete the credential file to re-authenticate:")
        logger.info(f"  rm {gauth._get_credential_filename(user_id)}")
        return

    if credentials and credentials.expired:
        logger.info(f"Credentials for '{user_id}' are expired, re-authenticating...")

    # Start authentication flow
    logger.info(f"Starting authentication for '{user_id}'...")

    auth_url = gauth.get_authorization_url(user_id, state=None)

    print(f"\n{'='*70}")
    print(f"  GOOGLE AUTHENTICATION REQUIRED")
    print(f"{'='*70}")
    print(f"\nAccount: {user_id}")
    print(f"\nOpening browser for authentication...")
    print(f"\nIf browser doesn't open automatically, visit this URL:")
    print(f"\n  {auth_url}")
    print(f"\n{'='*70}\n")

    # Open browser
    try:
        if sys.platform == "darwin":
            subprocess.Popen(['open', auth_url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif sys.platform == "win32":
            os.startfile(auth_url)
        else:
            webbrowser.open(auth_url)
    except Exception as e:
        logger.warning(f"Could not open browser automatically: {e}")
        logger.info("Please open the URL manually in your browser.")

    # Start callback server
    server_address = ('', 4100)
    httpd = HTTPServer(server_address, AuthCallbackHandler)
    httpd.auth_success = False

    logger.info("Waiting for authentication callback on http://localhost:4100/code...")
    logger.info("(Press Ctrl+C to cancel)")

    try:
        httpd.serve_forever()

        if httpd.auth_success:
            print(f"\n{'='*70}")
            print(f"  ✓ SUCCESS!")
            print(f"{'='*70}")
            print(f"\nAuthentication completed for '{user_id}'")
            print(f"\nYou can now use mcp-gsuite-enhanced with this account.")
            print(f"\nNext steps:")
            print(f"  1. Configure your MCP client (Cursor, Claude Desktop, etc.)")
            print(f"  2. Start using Google Workspace tools!")
            print(f"\n{'='*70}\n")
        else:
            print(f"\n{'='*70}")
            print(f"  ✗ FAILED")
            print(f"{'='*70}")
            print(f"\nAuthentication failed for '{user_id}'")
            print(f"\nCheck the error messages above and try again.")
            print(f"\n{'='*70}\n")
            sys.exit(1)

    except KeyboardInterrupt:
        print("\n\nAuthentication cancelled by user.")
        sys.exit(1)


if __name__ == "__main__":
    main()
