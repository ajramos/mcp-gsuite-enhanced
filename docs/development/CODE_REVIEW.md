# Code Review & Recommendations

**Project:** mcp-gsuite-enhanced v2.0.0
**Review Date:** 2025-10-31
**Reviewer:** Claude Code

## Executive Summary

This codebase provides a functional MCP server for Google Workspace integration with 27 tools. While the core functionality works, there are significant opportunities for improvement in security, maintainability, error handling, and testing. Priority should be given to addressing the **CRITICAL** security issues.

---

## 🔴 CRITICAL Issues (Must Fix)

### 1. Deprecated OAuth Library (Security Risk)

**Issue:** Using `oauth2client` which was deprecated in 2017 and is no longer maintained.

**Location:** `src/mcp_gsuite/gauth.py`, `pyproject.toml:25`

**Risk:** Security vulnerabilities, incompatibility with modern Python, no security patches.

**Recommendation:**
```python
# Replace oauth2client with google-auth
# Update pyproject.toml:
dependencies = [
    "google-auth>=2.23.0",
    "google-auth-oauthlib>=1.1.0",
    "google-auth-httplib2>=0.1.1",
]

# Rewrite gauth.py to use google.oauth2.credentials
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
```

**Impact:** High effort, but essential for security and long-term maintainability.

### 2. Insecure Credential Storage

**Issue:** OAuth tokens stored as plain JSON files with no encryption.

**Location:** `src/mcp_gsuite/gauth.py:139-146`

**Risk:** If filesystem is compromised, all Google account access is compromised.

**Recommendation:**
- Use system keychain/credential manager (keyring library)
- Or encrypt credentials at rest using cryptography library
- Add file permissions check (0600) on credential files
```python
import keyring
# Store: keyring.set_password("mcp-gsuite", user_id, credentials.to_json())
# Retrieve: keyring.get_password("mcp-gsuite", user_id)
```

### 3. Broad Exception Handling

**Issue:** 20+ instances of `except Exception as e` that catch all exceptions indiscriminately.

**Location:** Throughout `gmail.py`, `calendar.py`, `gauth.py`

**Risk:** Hides bugs, security issues, and makes debugging difficult.

**Recommendation:**
```python
# Bad (current):
try:
    result = api_call()
except Exception as e:
    logging.error(f"Error: {e}")
    return None

# Good:
from googleapiclient.errors import HttpError
try:
    result = api_call()
except HttpError as e:
    if e.resp.status == 404:
        logging.warning(f"Resource not found: {e}")
    elif e.resp.status == 403:
        logging.error(f"Permission denied: {e}")
    else:
        logging.error(f"API error: {e}", exc_info=True)
    raise
except ValueError as e:
    logging.error(f"Invalid input: {e}")
    raise
```

---

## 🟡 HIGH Priority Issues

### 4. No Input Validation/Sanitization

**Issue:** User inputs (email addresses, queries, IDs) not validated before passing to Google APIs.

**Risk:** Potential for injection attacks, malformed requests, unclear error messages.

**Recommendation:**
```python
import re
from email.utils import parseaddr

def validate_email(email: str) -> str:
    """Validate and normalize email address."""
    name, addr = parseaddr(email)
    if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', addr):
        raise ValueError(f"Invalid email address: {email}")
    return addr.strip().lower()

def validate_gmail_query(query: str) -> str:
    """Sanitize Gmail search query."""
    if len(query) > 1000:  # Gmail query length limit
        raise ValueError("Query too long")
    # Additional validation as needed
    return query.strip()
```

### 5. Missing Type Hints

**Issue:** Many functions lack type hints, making code harder to understand and maintain.

**Location:** Throughout codebase, especially in `gmail.py` and `calendar.py`

**Recommendation:**
```python
# Current:
def query_emails(self, query=None, max_results=100):

# Better:
from typing import Optional, List, Dict, Any

def query_emails(
    self,
    query: Optional[str] = None,
    max_results: int = 100
) -> List[Dict[str, Any]]:
```

Enable mypy in CI:
```bash
pip install mypy
mypy --strict src/
```

### 6. No Rate Limiting

**Issue:** No protection against API rate limit exhaustion.

**Risk:** Could hit Google API quotas and fail for all users.

**Recommendation:**
```python
from functools import wraps
import time
from collections import deque

class RateLimiter:
    def __init__(self, max_calls: int, period: float):
        self.max_calls = max_calls
        self.period = period
        self.calls = deque()

    def __call__(self, func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            now = time.time()
            # Remove old calls outside the period
            while self.calls and self.calls[0] < now - self.period:
                self.calls.popleft()

            if len(self.calls) >= self.max_calls:
                sleep_time = self.period - (now - self.calls[0])
                time.sleep(sleep_time)

            self.calls.append(time.time())
            return func(*args, **kwargs)
        return wrapper

# Usage:
@RateLimiter(max_calls=100, period=1.0)  # 100 calls per second
def query_emails(self, ...):
    ...
```

### 7. No Tests

**Issue:** Zero test coverage. No unit tests, integration tests, or e2e tests.

**Risk:** Regressions, breaking changes undetected.

**Recommendation:**
```python
# tests/test_gmail.py
import pytest
from unittest.mock import Mock, patch
from mcp_gsuite.gmail import GmailService

@patch('mcp_gsuite.gmail.build')
def test_query_emails_with_query(mock_build):
    mock_service = Mock()
    mock_build.return_value = mock_service

    # Setup mock response
    mock_service.users().messages().list().execute.return_value = {
        'messages': [{'id': '123'}]
    }

    gmail = GmailService(user_id='test@example.com')
    result = gmail.query_emails(query='is:unread', max_results=10)

    assert len(result) >= 0
    mock_service.users().messages().list.assert_called_once()

# Add to pyproject.toml:
[project.optional-dependencies]
dev = [
    "pytest>=7.4.0",
    "pytest-cov>=4.1.0",
    "pytest-asyncio>=0.21.0",
    "mypy>=1.5.0",
    "black>=23.7.0",
    "isort>=5.12.0",
    "ruff>=0.0.285"
]
```

### 8. Server.py is Too Large (773 lines)

**Issue:** All 27 tool definitions inline in `server.py`, violating single responsibility.

**Recommendation:**
```python
# src/mcp_gsuite/tool_registry.py
from typing import Dict, Type
from .toolhandler import ToolHandler
from .tools_gmail import *
from .tools_calendar import *

def get_tool_handlers() -> Dict[str, Type[ToolHandler]]:
    """Return registry of all tool handlers."""
    return {
        # Gmail tools
        "query_emails": QueryEmailsToolHandler,
        "get_email_by_id": GetEmailByIdToolHandler,
        # ... etc
    }

def get_tool_descriptions(accounts: List[AccountInfo]) -> List[Tool]:
    """Generate tool descriptions from handlers."""
    descriptions = []
    for handler_class in get_tool_handlers().values():
        handler = handler_class()
        descriptions.append(handler.get_tool_description())
    return descriptions

# Then in server.py:
from .tool_registry import get_tool_handlers, get_tool_descriptions

@server.list_tools()
async def handle_list_tools() -> list[types.Tool]:
    return get_tool_descriptions(accounts)
```

---

## 🟢 MEDIUM Priority Issues

### 9. No Async/Await in Service Layer

**Issue:** Server uses asyncio but all service calls are synchronous, blocking the event loop.

**Location:** `gmail.py`, `calendar.py`

**Recommendation:**
```python
# Use asyncio with thread executor for blocking Google API calls
import asyncio
from concurrent.futures import ThreadPoolExecutor

class GmailService:
    def __init__(self, user_id: str, executor: ThreadPoolExecutor):
        self.executor = executor
        # ...

    async def query_emails(self, query=None, max_results=100):
        """Async wrapper around Gmail API call."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self.executor,
            self._query_emails_sync,
            query,
            max_results
        )

    def _query_emails_sync(self, query, max_results):
        """Synchronous implementation."""
        # Current implementation here
```

### 10. No Credential Caching

**Issue:** Credentials read from disk on every tool call.

**Location:** `server.py:682-684`

**Recommendation:**
```python
from functools import lru_cache
import time

class CredentialCache:
    def __init__(self, ttl_seconds: int = 300):
        self.cache = {}
        self.ttl = ttl_seconds

    def get(self, user_id: str):
        if user_id in self.cache:
            creds, timestamp = self.cache[user_id]
            if time.time() - timestamp < self.ttl:
                return creds

        creds = gauth.get_stored_credentials(user_id=user_id)
        if creds:
            self.cache[user_id] = (creds, time.time())
        return creds

# In server.py:
cred_cache = CredentialCache(ttl_seconds=300)
credentials = cred_cache.get(user_id)
```

### 11. Duplicate Validation Logic

**Issue:** Every tool handler repeats the same `__user_id__` validation.

**Recommendation:**
```python
# In toolhandler.py:
class ToolHandler:
    def run_tool(self, args: dict) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
        # Base class validates common args
        user_id = self._validate_user_id(args)
        return self._execute(user_id, args)

    def _validate_user_id(self, args: dict) -> str:
        user_id = args.get(USER_ID_ARG)
        if not user_id:
            raise ValueError(f"Missing required argument: {USER_ID_ARG}")

        accounts = gauth.get_account_info()
        if user_id not in [a.email for a in accounts]:
            raise ValueError(f"Unknown account: {user_id}")

        return user_id

    def _execute(self, user_id: str, args: dict) -> Sequence[...]:
        raise NotImplementedError()
```

### 12. Inconsistent Error Responses

**Issue:** Some handlers return empty lists, others return error messages, no consistent pattern.

**Examples:**
- `gmail.py:173` returns `[]` on error
- `tools_gmail.py:113` returns `TextContent` with error message

**Recommendation:**
```python
# Define standard error responses
from mcp.types import ErrorCode

def create_error_response(message: str, code: ErrorCode = ErrorCode.InternalError):
    return [TextContent(
        type="text",
        text=json.dumps({
            "error": True,
            "message": message,
            "code": code.value
        })
    )]

# Use consistently:
if email is None:
    return create_error_response(
        f"Email not found: {email_id}",
        ErrorCode.InvalidRequest
    )
```

### 13. No Logging Configuration

**Issue:** Hardcoded `logging.basicConfig(level=logging.INFO)` in `server.py:18`

**Recommendation:**
```python
# src/mcp_gsuite/logging_config.py
import logging
import os

def setup_logging():
    level = os.getenv('MCP_GSUITE_LOG_LEVEL', 'INFO')
    format_str = os.getenv(
        'MCP_GSUITE_LOG_FORMAT',
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    logging.basicConfig(
        level=getattr(logging, level),
        format=format_str,
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('mcp-gsuite.log')  # Optional
        ]
    )
```

### 14. Email Body Encoding Issues

**Issue:** Assumes UTF-8 encoding when decoding base64 email bodies.

**Location:** `gmail.py:95, 101, 112, 124`

**Risk:** Will crash on emails with different encodings.

**Recommendation:**
```python
def _safe_decode(self, data: str, default_encoding: str = 'utf-8') -> str:
    """Safely decode base64 data with fallback encodings."""
    decoded_bytes = base64.urlsafe_b64decode(data)

    # Try common encodings
    for encoding in [default_encoding, 'latin-1', 'iso-8859-1', 'ascii']:
        try:
            return decoded_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue

    # Last resort: decode with errors='replace'
    return decoded_bytes.decode(default_encoding, errors='replace')
```

---

## 🔵 LOW Priority Issues (Nice to Have)

### 15. No CI/CD Pipeline

**Recommendation:** Add GitHub Actions workflow:

```yaml
# .github/workflows/ci.yml
name: CI

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.10", "3.11", "3.12", "3.13"]

    steps:
    - uses: actions/checkout@v4
    - uses: actions/setup-python@v5
      with:
        python-version: ${{ matrix.python-version }}

    - name: Install uv
      run: pip install uv

    - name: Install dependencies
      run: uv sync --all-extras

    - name: Run linters
      run: |
        uv run ruff check src/
        uv run black --check src/
        uv run mypy src/

    - name: Run tests
      run: uv run pytest --cov=src/ --cov-report=xml

    - name: Upload coverage
      uses: codecov/codecov-action@v3
```

### 16. No Retry Logic for API Calls

**Recommendation:**
```python
from tenacity import retry, stop_after_attempt, wait_exponential
from googleapiclient.errors import HttpError

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=lambda e: isinstance(e, HttpError) and e.resp.status >= 500
)
def _call_api_with_retry(self, api_func, *args, **kwargs):
    return api_func(*args, **kwargs).execute()
```

### 17. No Metrics/Monitoring

**Recommendation:**
```python
# Track tool usage, latency, errors
import time
from collections import Counter, defaultdict

class Metrics:
    def __init__(self):
        self.call_counts = Counter()
        self.error_counts = Counter()
        self.latencies = defaultdict(list)

    def record_call(self, tool_name: str, latency: float, success: bool):
        self.call_counts[tool_name] += 1
        if not success:
            self.error_counts[tool_name] += 1
        self.latencies[tool_name].append(latency)

    def get_stats(self) -> dict:
        return {
            "calls": dict(self.call_counts),
            "errors": dict(self.error_counts),
            "avg_latency": {
                tool: sum(lats) / len(lats)
                for tool, lats in self.latencies.items()
            }
        }
```

### 18. Version Pinning in Dependencies

**Issue:** No version constraints in `pyproject.toml`

**Current:**
```toml
dependencies = [
    "google-api-python-client>=2.171.0",
    "mcp>=1.3.0",
]
```

**Recommendation:**
```toml
dependencies = [
    "google-api-python-client>=2.171.0,<3.0.0",
    "mcp>=1.3.0,<2.0.0",
    "google-auth>=2.23.0,<3.0.0",
    "google-auth-oauthlib>=1.1.0,<2.0.0",
    "pytz>=2024.2,<2025.0",
]
```

### 19. Magic Strings and Constants

**Issue:** Port numbers, file paths hardcoded throughout code.

**Recommendation:**
```python
# src/mcp_gsuite/config.py
import os
from pathlib import Path

class Config:
    # OAuth
    OAUTH_CALLBACK_PORT = int(os.getenv('MCP_OAUTH_PORT', '4100'))
    OAUTH_REDIRECT_URI = f'http://localhost:{OAUTH_CALLBACK_PORT}/code'

    # Files
    PROJECT_ROOT = Path(__file__).parent.parent.parent
    DEFAULT_GAUTH_FILE = PROJECT_ROOT / '.gauth.json'
    DEFAULT_ACCOUNTS_FILE = PROJECT_ROOT / '.accounts.json'
    CREDENTIALS_DIR = PROJECT_ROOT

    # API Limits
    GMAIL_MAX_RESULTS = 500
    CALENDAR_MAX_RESULTS = 2500

    # Timeouts
    API_TIMEOUT = 30
    OAUTH_TIMEOUT = 300

config = Config()
```

### 20. Documentation Strings

**Issue:** Many functions lack comprehensive docstrings.

**Recommendation:** Use Google-style docstrings:
```python
def create_calendar_event(
    self,
    summary: str,
    start_time: str,
    end_time: str,
    attendees: Optional[List[str]] = None,
    create_meet_link: bool = False
) -> Dict[str, Any]:
    """Create a new calendar event with optional Google Meet link.

    Args:
        summary: The event title/name
        start_time: ISO 8601 formatted start time (e.g., '2024-12-25T10:00:00Z')
        end_time: ISO 8601 formatted end time
        attendees: Optional list of attendee email addresses
        create_meet_link: Whether to generate a Google Meet conference link

    Returns:
        Dictionary containing the created event data including:
            - id: The event ID
            - summary: Event title
            - hangoutLink: Google Meet link (if create_meet_link=True)
            - attendees: List of attendee objects

    Raises:
        ValueError: If start_time or end_time are invalid
        HttpError: If the Calendar API request fails

    Example:
        >>> service.create_calendar_event(
        ...     summary="Team Standup",
        ...     start_time="2024-12-25T10:00:00Z",
        ...     end_time="2024-12-25T10:30:00Z",
        ...     attendees=["team@example.com"],
        ...     create_meet_link=True
        ... )
    """
```

---

## Recommended Action Plan

### Phase 1: Critical Security (Week 1-2)
1. ✅ Replace oauth2client with google-auth
2. ✅ Add input validation for all user inputs
3. ✅ Replace broad exception handlers with specific ones
4. ✅ Implement secure credential storage

### Phase 2: Code Quality (Week 3-4)
5. ✅ Add type hints throughout codebase
6. ✅ Set up pytest with basic test coverage
7. ✅ Refactor server.py (extract tool registry)
8. ✅ Add linting/formatting (ruff, black, mypy)

### Phase 3: Reliability (Week 5-6)
9. ✅ Add rate limiting
10. ✅ Implement credential caching
11. ✅ Add retry logic for API calls
12. ✅ Standardize error responses

### Phase 4: Infrastructure (Week 7-8)
13. ✅ Set up CI/CD pipeline
14. ✅ Add metrics/monitoring
15. ✅ Improve logging configuration
16. ✅ Add comprehensive documentation

---

## Positive Aspects

**Strengths of current implementation:**
1. ✅ Clean tool handler abstraction with base class
2. ✅ Multi-account support is well-designed
3. ✅ Comprehensive Gmail API coverage (22 tools)
4. ✅ Working Google Meet integration
5. ✅ Good separation between service layer and handlers
6. ✅ Helpful utility scripts (auth_setup.py, cursor_setup.py)
7. ✅ Clear README with good examples

---

## Conclusion

This is a functional MCP server with good feature coverage, but it needs significant security and quality improvements before production use. The critical issues (deprecated library, insecure storage, broad exception handling) should be addressed immediately. The codebase would benefit from tests, better error handling, and modernization to use current Google auth libraries.

**Estimated effort for all improvements:** 6-8 weeks with 1 developer

**Minimum viable improvements (Critical + High):** 2-3 weeks
