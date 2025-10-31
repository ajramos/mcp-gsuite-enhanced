# Testing Instructions for Phase 1

**Status:** Import errors fixed ✅  
**Ready for:** Manual authentication testing

---

## Prerequisites

✅ Dependencies installed (`uv sync` completed)  
✅ Import errors fixed  
⏳ Need: `.gauth.json` and `.accounts.json` files

---

## Quick Start Testing

### Step 1: Verify Setup Files

Check if you have the required configuration files:

```bash
# Check for OAuth client secrets
ls -la .gauth.json

# Check for accounts configuration  
ls -la .accounts.json
```

**If missing `.gauth.json`:**
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a project (or select existing)
3. Enable Gmail API and Google Calendar API
4. Create OAuth 2.0 credentials (Desktop application)
5. Download as `.gauth.json` in project root

**If missing `.accounts.json`:**
```bash
cat > .accounts.json << 'ACCOUNTS'
{
  "accounts": [
    {
      "email": "your-email@gmail.com",
      "account_type": "personal",
      "extra_info": "Main account for testing"
    }
  ]
}
ACCOUNTS
```

### Step 2: Test Authentication

```bash
# Run auth setup with your email
uv run python scripts/auth_setup.py your-email@gmail.com
```

**Expected behavior:**
1. Script prints authentication URL
2. Browser opens to Google OAuth consent screen
3. You grant permissions
4. Browser shows "✓ Authentication Successful!"
5. Terminal shows success message
6. File `.oauth2.your-email@gmail.com.json` is created

**Common issues:**
- **Port 4100 in use:** `lsof -i :4100` and kill the process
- **Browser doesn't open:** Manually copy URL from terminal
- **"Account not in .accounts.json":** Check email matches exactly

### Step 3: Verify Credential File

```bash
# Check credential file was created
ls -la .oauth2.*.json

# Verify format (should show new google-auth format)
cat .oauth2.your-email@gmail.com.json | jq '.' | head -20
```

**Expected fields:**
- `token` (not `access_token` - that's old format)
- `refresh_token`
- `scopes` (array)
- `expiry`

### Step 4: Test MCP Server

```bash
# Start MCP Inspector
npx @modelcontextprotocol/inspector uv --directory . run mcp-gsuite-enhanced
```

This will open a browser with the MCP Inspector interface.

**In the Inspector, test these tools:**

1. **list_calendars**
   ```json
   {
     "__user_id__": "your-email@gmail.com"
   }
   ```
   Expected: Returns list of your calendars

2. **query_emails**
   ```json
   {
     "__user_id__": "your-email@gmail.com",
     "max_results": 5
   }
   ```
   Expected: Returns 5 most recent emails

3. **get_email_by_id**
   ```json
   {
     "__user_id__": "your-email@gmail.com",
     "email_id": "<id-from-previous-query>"
   }
   ```
   Expected: Returns full email details

---

## Testing Credential Refresh

Test that automatic token refresh works:

```bash
# This script tests credential refresh
uv run python -c "
import sys
sys.path.insert(0, 'src')
from mcp_gsuite import gauth

user_id = 'your-email@gmail.com'
creds = gauth.get_stored_credentials(user_id)

if creds:
    print(f'✓ Credentials loaded for {user_id}')
    print(f'  Token valid: {not creds.expired}')
    print(f'  Has refresh token: {bool(creds.refresh_token)}')
else:
    print(f'✗ No credentials found for {user_id}')
"
```

---

## Testing Multiple Accounts

If you have multiple accounts configured:

```bash
# Authenticate second account
uv run python scripts/auth_setup.py second-email@gmail.com

# Test both in MCP Inspector
# Use different __user_id__ values for each
```

---

## Success Criteria

✅ **Authentication works:**
- Browser OAuth flow completes
- Credential file created
- No errors in terminal

✅ **MCP Server works:**
- Server starts without errors
- All 27 tools listed
- Can call tools successfully

✅ **Credential refresh works:**
- Expired tokens automatically refresh
- No manual intervention needed

---

## If Everything Works

1. **Commit the fix:**
   ```bash
   git status
   # Already committed: fix(auth): fix module import path
   ```

2. **Push to GitHub:**
   ```bash
   git push origin feat/google-auth-migration
   ```

3. **Create Pull Request:**
   - Go to GitHub repository
   - Create PR from `feat/google-auth-migration` to `main`
   - Title: `feat: Migrate from oauth2client to google-auth`
   - Use description template from PHASE1_SUMMARY.md

4. **After PR review, merge:**
   ```bash
   git checkout main
   git merge --no-ff feat/google-auth-migration
   git push origin main
   git tag -a v2.1.0 -m "Release v2.1.0: OAuth migration"
   git push origin v2.1.0
   ```

---

## If Something Breaks

Report back with:
1. Which step failed
2. Exact error message
3. Output of these commands:
   ```bash
   uv run python --version
   ls -la .gauth.json .accounts.json .oauth2.*.json
   git log --oneline -5
   ```

We'll debug and fix together!

---

## Quick Command Reference

```bash
# Install dependencies
uv sync

# Authenticate account
uv run python scripts/auth_setup.py your@email.com

# Check credential format
cat .oauth2.your@email.com.json | jq .

# Start MCP Inspector
npx @modelcontextprotocol/inspector uv --directory . run mcp-gsuite-enhanced

# Test credential loading
uv run python -c "import sys; sys.path.insert(0, 'src'); from mcp_gsuite import gauth; print(gauth.get_stored_credentials('your@email.com'))"
```

---

**Current Status:** Ready for authentication testing ✅

**Next:** Run through Steps 1-4 above
