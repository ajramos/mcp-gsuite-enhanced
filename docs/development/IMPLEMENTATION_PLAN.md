# Implementation Plan: Critical Security & Reliability Fixes

**Goal:** Secure, robust personal tool - NOT enterprise overengineering

**Timeline:** 1-2 weeks of focused work

---

## Prioritized Issues (Personal Tool Focus)

### ✅ MUST FIX (Security Critical)
1. **Migrate oauth2client → google-auth** (deprecated library from 2017)
2. **Fix broad exception handling** (hiding bugs and making debugging impossible)
3. **Add input validation** (prevent crashes and weird behavior)

### ✅ SHOULD FIX (Quality of Life)
4. **Add type hints to key functions** (30 min effort, huge maintainability gain)
5. **Add smoke tests** (verify it actually works after changes)

### ❌ SKIP (Overengineering for personal use)
- ~~Secure credential storage with keychain~~ (filesystem is fine for personal use)
- ~~Rate limiting~~ (personal use won't hit API limits)
- ~~Metrics/monitoring~~ (overkill)
- ~~CI/CD pipeline~~ (manual testing is fine)
- ~~Credential caching~~ (not needed)
- ~~Retry logic~~ (can manually retry)

---

## Git Workflow

```bash
main (protected)
  ↑
  PR #1: feat/google-auth-migration
  PR #2: feat/exception-handling
  PR #3: feat/input-validation
  PR #4: feat/type-hints
  PR #5: feat/smoke-tests
```

**Branch naming:** `feat/issue-name` or `fix/issue-name`

**Commit style:**
```
feat(auth): migrate from oauth2client to google-auth

- Replace oauth2client with google-auth and google-auth-oauthlib
- Update gauth.py to use modern OAuth2 flow
- Update auth_setup.py callback server
- Tested with personal Gmail account

Closes #1
```

---

## Implementation Phases

### Phase 1: OAuth Migration (Branch: `feat/google-auth-migration`)

**Files to modify:**
- `pyproject.toml` - Update dependencies
- `src/mcp_gsuite/gauth.py` - Rewrite auth functions
- `auth_setup.py` - Update callback server
- `MIGRATION_GUIDE.md` - Document how users migrate credentials

**Testing checklist:**
- [ ] Run `auth_setup.py` and complete OAuth flow
- [ ] Verify `.oauth2.{email}.json` is created correctly
- [ ] Test `query_emails` tool via MCP Inspector
- [ ] Test `list_calendars` tool via MCP Inspector
- [ ] Test credential refresh (delete access_token from file)

**Estimated time:** 4-6 hours

**Commits:**
1. `deps: update oauth dependencies in pyproject.toml`
2. `feat(auth): implement google-auth credential flow`
3. `feat(auth): update auth_setup.py for new flow`
4. `docs: add migration guide for credential format change`

---

### Phase 2: Exception Handling (Branch: `feat/exception-handling`)

**Strategy:** Fix the most important ones, not every single exception

**Files to modify:**
- `src/mcp_gsuite/gmail.py` - Fix 10 critical handlers
- `src/mcp_gsuite/calendar.py` - Fix 5 critical handlers
- `src/mcp_gsuite/gauth.py` - Fix 2 critical handlers

**Pattern to apply:**
```python
# BEFORE (bad)
try:
    result = self.service.users().messages().get(...)
except Exception as e:
    logging.error(f"Error: {e}")
    return None

# AFTER (good)
from googleapiclient.errors import HttpError

try:
    result = self.service.users().messages().get(...)
except HttpError as e:
    if e.resp.status == 404:
        logging.warning(f"Email not found: {email_id}")
        return None
    elif e.resp.status == 403:
        logging.error(f"Permission denied - check OAuth scopes: {e}")
        raise
    else:
        logging.error(f"Gmail API error: {e}")
        raise
except Exception as e:
    logging.error(f"Unexpected error retrieving email: {e}", exc_info=True)
    raise
```

**Testing checklist:**
- [ ] Test with invalid email ID (404 case)
- [ ] Test with valid email ID (happy path)
- [ ] Verify helpful error messages in logs
- [ ] Test calendar operations similarly

**Estimated time:** 3-4 hours

**Commits:**
1. `fix(gmail): improve exception handling in email retrieval`
2. `fix(gmail): improve exception handling in draft operations`
3. `fix(calendar): improve exception handling in event operations`

---

### Phase 3: Input Validation (Branch: `feat/input-validation`)

**Strategy:** Validate at service layer, keep it simple

**Files to create/modify:**
- `src/mcp_gsuite/validators.py` (new file)
- `src/mcp_gsuite/gmail.py` - Add validation calls
- `src/mcp_gsuite/calendar.py` - Add validation calls

**Create simple validators:**
```python
# src/mcp_gsuite/validators.py
import re
from email.utils import parseaddr
from typing import Optional

class ValidationError(ValueError):
    """Raised when input validation fails."""
    pass

def validate_email(email: str) -> str:
    """Validate email address format."""
    if not email or not isinstance(email, str):
        raise ValidationError("Email address is required")

    name, addr = parseaddr(email)
    if not re.match(r'^[^@]+@[^@]+\.[^@]+$', addr):
        raise ValidationError(f"Invalid email format: {email}")

    return addr.strip()

def validate_email_list(emails: str) -> list[str]:
    """Validate comma-separated email list."""
    if not emails:
        return []

    validated = []
    for email in emails.split(','):
        email = email.strip()
        if email:
            validated.append(validate_email(email))
    return validated

def validate_message_id(msg_id: str) -> str:
    """Validate Gmail message ID format."""
    if not msg_id or not isinstance(msg_id, str):
        raise ValidationError("Message ID is required")

    # Gmail IDs are alphanumeric
    if not re.match(r'^[a-zA-Z0-9]+$', msg_id):
        raise ValidationError(f"Invalid message ID format: {msg_id}")

    return msg_id

def validate_max_results(value: Optional[int], min_val: int, max_val: int) -> int:
    """Validate max_results parameter."""
    if value is None:
        return min(100, max_val)

    if not isinstance(value, int):
        raise ValidationError(f"max_results must be integer, got {type(value)}")

    if value < min_val or value > max_val:
        raise ValidationError(f"max_results must be between {min_val} and {max_val}")

    return value
```

**Testing checklist:**
- [ ] Test with invalid email addresses
- [ ] Test with invalid message IDs
- [ ] Test with out-of-range max_results
- [ ] Verify normal operations still work

**Estimated time:** 2-3 hours

**Commits:**
1. `feat(validation): add input validators module`
2. `feat(gmail): add input validation to email operations`
3. `feat(calendar): add input validation to calendar operations`

---

### Phase 4: Type Hints (Branch: `feat/type-hints`)

**Strategy:** Focus on public APIs, not internal helpers

**Files to modify:**
- `src/mcp_gsuite/gmail.py` - Add types to main methods
- `src/mcp_gsuite/calendar.py` - Add types to main methods
- `src/mcp_gsuite/gauth.py` - Add types to main methods

**Example:**
```python
from typing import Optional, List, Dict, Any, Tuple

def query_emails(
    self,
    query: Optional[str] = None,
    max_results: int = 100
) -> List[Dict[str, Any]]:
    """Query emails from Gmail."""
    ...

def get_email_by_id_with_attachments(
    self,
    email_id: str
) -> Tuple[Optional[Dict[str, Any]], Dict[str, Any]]:
    """Fetch complete email with attachments."""
    ...
```

**Testing checklist:**
- [ ] Run `mypy src/mcp_gsuite/gmail.py` (fix obvious issues only)
- [ ] Verify code still runs correctly

**Estimated time:** 1-2 hours

**Commits:**
1. `feat(types): add type hints to gmail service`
2. `feat(types): add type hints to calendar service`
3. `feat(types): add type hints to auth module`

---

### Phase 5: Smoke Tests (Branch: `feat/smoke-tests`)

**Strategy:** Not comprehensive test coverage - just verify it works

**Files to create:**
- `tests/__init__.py`
- `tests/test_smoke.py`
- `pyproject.toml` - Add pytest to dev dependencies

**Simple smoke test:**
```python
# tests/test_smoke.py
"""
Smoke tests - verify basic functionality works.
These require valid credentials in .oauth2.{email}.json
"""
import pytest
import os
from src.mcp_gsuite import gauth
from src.mcp_gsuite.gmail import GmailService
from src.mcp_gsuite.calendar import CalendarService

# Skip if no credentials available
SKIP_IF_NO_CREDS = pytest.mark.skipif(
    not os.path.exists('.accounts.json'),
    reason="No credentials configured"
)

@SKIP_IF_NO_CREDS
def test_can_load_accounts():
    """Verify accounts.json can be loaded."""
    accounts = gauth.get_account_info()
    assert len(accounts) > 0
    assert accounts[0].email

@SKIP_IF_NO_CREDS
def test_gmail_service_initializes():
    """Verify Gmail service can initialize."""
    accounts = gauth.get_account_info()
    user_id = accounts[0].email

    creds = gauth.get_stored_credentials(user_id=user_id)
    if not creds:
        pytest.skip("No stored credentials")

    service = GmailService(user_id=user_id)
    assert service.service is not None

@SKIP_IF_NO_CREDS
def test_calendar_service_initializes():
    """Verify Calendar service can initialize."""
    accounts = gauth.get_account_info()
    user_id = accounts[0].email

    creds = gauth.get_stored_credentials(user_id=user_id)
    if not creds:
        pytest.skip("No stored credentials")

    service = CalendarService(user_id=user_id)
    assert service.service is not None

@SKIP_IF_NO_CREDS
def test_can_query_emails():
    """Verify can query emails without crashing."""
    accounts = gauth.get_account_info()
    user_id = accounts[0].email

    creds = gauth.get_stored_credentials(user_id=user_id)
    if not creds:
        pytest.skip("No stored credentials")

    service = GmailService(user_id=user_id)
    # Just verify it doesn't crash - don't assert results
    result = service.query_emails(query="", max_results=1)
    assert isinstance(result, list)

@SKIP_IF_NO_CREDS
def test_can_list_calendars():
    """Verify can list calendars without crashing."""
    accounts = gauth.get_account_info()
    user_id = accounts[0].email

    creds = gauth.get_stored_credentials(user_id=user_id)
    if not creds:
        pytest.skip("No stored credentials")

    service = CalendarService(user_id=user_id)
    result = service.list_calendars()
    assert isinstance(result, list)
```

**Add to pyproject.toml:**
```toml
[project.optional-dependencies]
dev = [
    "pytest>=7.4.0",
    "mypy>=1.5.0",
]
```

**Testing checklist:**
- [ ] Run `uv sync --all-extras`
- [ ] Run `pytest tests/` and verify all pass
- [ ] Run without credentials and verify graceful skips

**Estimated time:** 2 hours

**Commits:**
1. `test: add pytest to dev dependencies`
2. `test: add smoke tests for basic functionality`

---

## Execution Guide

### 1. Setup
```bash
# Ensure you're on latest main
git checkout main
git pull origin main

# Create a backup of your credentials (just in case)
cp .oauth2.*.json ~/.backup/ 2>/dev/null || true
cp .accounts.json ~/.backup/ 2>/dev/null || true
```

### 2. For Each Phase

```bash
# Start new branch
git checkout main
git checkout -b feat/google-auth-migration

# Make changes incrementally with small commits
# ... edit files ...
git add src/mcp_gsuite/gauth.py
git commit -m "feat(auth): implement google-auth credential flow"

# ... more edits ...
git add auth_setup.py
git commit -m "feat(auth): update auth_setup.py for new flow"

# Test thoroughly
python scripts/auth_setup.py your-email@gmail.com
npx @modelcontextprotocol/inspector uv --directory . run mcp-gsuite-enhanced

# Push and create PR
git push origin feat/google-auth-migration

# On GitHub: Create Pull Request
# Title: "feat: Migrate from oauth2client to google-auth"
# Description:
#   - Replaces deprecated oauth2client library
#   - Updates to modern google-auth flow
#   - Tested with personal Gmail account
#   - Breaking change: Requires re-authentication
```

### 3. PR Review Checklist (Self-Review)

Before merging each PR, verify:
- [ ] Code changes are minimal and focused
- [ ] All changes tested manually via MCP Inspector
- [ ] No credentials accidentally committed
- [ ] Commit messages are clear
- [ ] Branch builds successfully
- [ ] Auth still works, tools still work
- [ ] No regressions in existing functionality

### 4. Merge to Main

```bash
# After PR approved (by you):
# Use GitHub UI to merge (creates merge commit)
# Or locally:
git checkout main
git merge --no-ff feat/google-auth-migration
git push origin main

# Delete feature branch
git branch -d feat/google-auth-migration
git push origin --delete feat/google-auth-migration
```

---

## Testing Strategy (Pragmatic)

### Manual Testing (Required for each PR)

```bash
# 1. Authentication
python scripts/auth_setup.py your-email@gmail.com
# ✓ OAuth flow completes
# ✓ Credential file created
# ✓ No errors in console

# 2. MCP Inspector Testing
npx @modelcontextprotocol/inspector uv --directory . run mcp-gsuite-enhanced

# In Inspector, test:
# ✓ list_calendars - returns calendars
# ✓ query_emails - returns emails
# ✓ get_email_by_id - returns email details
# ✓ create_calendar_event - creates event
# ✓ send_email - sends email (to yourself)

# 3. Cursor Integration (if you use Cursor)
# ✓ Ask Cursor to list calendars
# ✓ Ask Cursor to check emails
# ✓ Verify responses are correct
```

### Automated Testing (Nice to have)

```bash
# After Phase 5 only
uv sync --all-extras
pytest tests/
```

---

## Success Criteria

### Phase 1 Complete When:
- ✅ Can authenticate with google-auth
- ✅ Old oauth2client removed from dependencies
- ✅ Credentials work with Gmail and Calendar APIs
- ✅ Migration guide written

### Phase 2 Complete When:
- ✅ Specific exceptions replace broad `except Exception`
- ✅ Error messages are helpful
- ✅ Invalid inputs produce clear errors

### Phase 3 Complete When:
- ✅ Invalid emails are rejected
- ✅ Invalid IDs are rejected
- ✅ Helpful validation errors displayed

### Phase 4 Complete When:
- ✅ Main functions have type hints
- ✅ mypy passes (or only minor issues)

### Phase 5 Complete When:
- ✅ Smoke tests pass
- ✅ Can verify changes don't break core functionality

---

## Timeline Estimate

| Phase | Effort | When |
|-------|--------|------|
| Phase 1: OAuth Migration | 4-6 hours | Week 1 Mon-Tue |
| Phase 2: Exception Handling | 3-4 hours | Week 1 Wed |
| Phase 3: Input Validation | 2-3 hours | Week 1 Thu |
| Phase 4: Type Hints | 1-2 hours | Week 1 Fri |
| Phase 5: Smoke Tests | 2 hours | Week 2 Mon |
| **Total** | **12-17 hours** | **~2 weeks part-time** |

---

## Rollback Plan

If anything breaks:

```bash
# Revert to previous main
git checkout main
git reset --hard HEAD~1  # Undo last merge
git push origin main --force

# Restore old credentials if needed
cp ~/.backup/.oauth2.*.json .
cp ~/.backup/.accounts.json .

# Reinstall old dependencies
git checkout HEAD~1 -- pyproject.toml
uv sync
```

---

## Notes

- **No overengineering:** This plan skips enterprise features (monitoring, CI/CD, advanced caching)
- **Personal tool focus:** Filesystem credentials are fine, manual testing is fine
- **Incremental approach:** Each phase is independently useful
- **Can stop anytime:** Phases 1-3 are critical, 4-5 are nice-to-have
- **Clean git history:** Small commits, focused PRs, easy to review and rollback

**Recommendation:** Do Phase 1-3 for sure (security), Phase 4-5 optional (quality of life).
