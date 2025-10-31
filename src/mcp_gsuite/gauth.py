"""Google OAuth2 authentication using modern google-auth library."""
import logging
import os
import json
import argparse
from typing import Optional, List
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import pydantic


def get_gauth_file() -> str:
    """Get path to OAuth2 client secrets file from command line args."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--gauth-file",
        type=str,
        default="./.gauth.json",
        help="Path to client secrets file",
    )
    args, _ = parser.parse_known_args()
    return args.gauth_file


CLIENTSECRETS_LOCATION = get_gauth_file()

REDIRECT_URI = 'http://localhost:4100/code'
SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://mail.google.com/",
    "https://www.googleapis.com/auth/calendar"
]


class AccountInfo(pydantic.BaseModel):
    """Information about a configured Google account."""
    email: str
    account_type: str
    extra_info: str

    def __init__(self, email: str, account_type: str, extra_info: str = ""):
        super().__init__(email=email, account_type=account_type, extra_info=extra_info)

    def to_description(self):
        return f"Account for email: {self.email} of type: {self.account_type}. Extra info for: {self.extra_info}"


def get_accounts_file() -> str:
    """Get path to accounts configuration file from command line args."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--accounts-file",
        type=str,
        default="./.accounts.json",
        help="Path to accounts configuration file",
    )
    args, _ = parser.parse_known_args()
    return args.accounts_file


def get_account_info() -> List[AccountInfo]:
    """Load account information from accounts configuration file."""
    accounts_file = get_accounts_file()
    with open(accounts_file) as f:
        data = json.load(f)
        accounts = data.get("accounts", [])
        return [AccountInfo.model_validate(acc) for acc in accounts]


def get_credentials_dir() -> str:
    """Get directory path for storing OAuth2 credentials."""
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--credentials-dir",
        type=str,
        default=".",
        help="Directory to store OAuth2 credentials",
    )
    args, _ = parser.parse_known_args()
    return args.credentials_dir


def _get_credential_filename(user_id: str) -> str:
    """Get filename for storing user's OAuth2 credentials."""
    creds_dir = get_credentials_dir()
    return os.path.join(creds_dir, f".oauth2.{user_id}.json")


def get_stored_credentials(user_id: str) -> Optional[Credentials]:
    """Retrieve stored credentials for the provided user ID.

    Args:
        user_id: User's email address.

    Returns:
        google.oauth2.credentials.Credentials if found and valid, None otherwise.
    """
    try:
        cred_file_path = _get_credential_filename(user_id=user_id)
        if not os.path.exists(cred_file_path):
            logging.warning(f"No stored OAuth2 credentials yet at path: {cred_file_path}")
            return None

        # Load credentials from file
        creds = Credentials.from_authorized_user_file(cred_file_path, SCOPES)

        # Refresh if expired
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                # Save refreshed credentials
                store_credentials(creds, user_id)
                logging.info(f"Refreshed expired credentials for {user_id}")
            except Exception as e:
                logging.error(f"Failed to refresh credentials for {user_id}: {e}")
                return None

        return creds

    except Exception as e:
        logging.error(f"Error loading credentials for {user_id}: {e}")
        return None


def store_credentials(credentials: Credentials, user_id: str):
    """Store OAuth 2.0 credentials to file.

    Args:
        credentials: google.oauth2.credentials.Credentials instance
        user_id: User's email address
    """
    cred_file_path = _get_credential_filename(user_id=user_id)
    os.makedirs(os.path.dirname(cred_file_path) if os.path.dirname(cred_file_path) else '.', exist_ok=True)

    # Save credentials to file
    with open(cred_file_path, "w") as f:
        f.write(credentials.to_json())

    logging.info(f"Stored credentials for {user_id} at {cred_file_path}")


def get_authorization_url(email_address: str, state: Optional[str] = None) -> str:
    """Get the authorization URL for OAuth2 flow.

    Args:
        email_address: User's email address (for login hint)
        state: Optional state parameter for CSRF protection

    Returns:
        Authorization URL to redirect the user to
    """
    # Read client secrets
    flow = InstalledAppFlow.from_client_secrets_file(
        CLIENTSECRETS_LOCATION,
        scopes=SCOPES,
        redirect_uri=REDIRECT_URI
    )

    # Generate authorization URL with login hint
    authorization_url, _ = flow.authorization_url(
        access_type='offline',
        include_granted_scopes='true',
        login_hint=email_address,
        prompt='consent',  # Force consent to ensure refresh token
        state=state
    )

    return authorization_url


def exchange_code_for_credentials(authorization_code: str, state: Optional[str] = None) -> Credentials:
    """Exchange authorization code for credentials.

    Args:
        authorization_code: Authorization code from OAuth callback
        state: Optional state parameter for verification

    Returns:
        google.oauth2.credentials.Credentials instance

    Raises:
        Exception: If code exchange fails
    """
    try:
        flow = InstalledAppFlow.from_client_secrets_file(
            CLIENTSECRETS_LOCATION,
            scopes=SCOPES,
            redirect_uri=REDIRECT_URI,
            state=state
        )

        # Exchange code for credentials
        flow.fetch_token(code=authorization_code)
        credentials = flow.credentials

        if not credentials:
            raise Exception("Failed to obtain credentials from authorization code")

        return credentials

    except Exception as e:
        logging.error(f"Error exchanging authorization code: {e}")
        raise


def get_user_info(credentials: Credentials) -> dict:
    """Get user information from Google OAuth2 API.

    Args:
        credentials: google.oauth2.credentials.Credentials instance

    Returns:
        Dictionary containing user info including email

    Raises:
        Exception: If user info cannot be retrieved
    """
    try:
        service = build('oauth2', 'v2', credentials=credentials)
        user_info = service.userinfo().get().execute()

        if not user_info or 'email' not in user_info:
            raise Exception("Could not retrieve user email from user info")

        return user_info

    except Exception as e:
        logging.error(f"Error getting user info: {e}")
        raise


def get_credentials(authorization_code: str, state: Optional[str] = None) -> Credentials:
    """Get credentials from authorization code and store them.

    This function exchanges the authorization code for credentials,
    retrieves the user's email, and stores the credentials.

    Args:
        authorization_code: Authorization code from OAuth callback
        state: Optional state parameter for verification

    Returns:
        google.oauth2.credentials.Credentials instance

    Raises:
        Exception: If credential exchange or storage fails
    """
    # Exchange code for credentials
    credentials = exchange_code_for_credentials(authorization_code, state)

    # Get user email
    user_info = get_user_info(credentials)
    email_address = user_info.get('email')

    if not email_address:
        raise Exception("Could not determine user email address")

    # Verify this account is configured
    accounts = get_account_info()
    if email_address not in [a.email for a in accounts]:
        raise Exception(
            f"Account {email_address} is not configured in .accounts.json. "
            f"Available accounts: {', '.join([a.email for a in accounts])}"
        )

    # Store credentials
    store_credentials(credentials, user_id=email_address)

    logging.info(f"Successfully authenticated {email_address}")
    return credentials
