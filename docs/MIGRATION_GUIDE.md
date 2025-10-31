# Migration Guide: OAuth2 Library Upgrade

**Version:** 2.0.0 → 2.1.0
**Breaking Change:** OAuth2 library migration

---

## What Changed?

We've migrated from the **deprecated `oauth2client`** library (unmaintained since 2017) to the **modern `google-auth`** library for better security and ongoing support.

**Impact:** You need to re-authenticate your Google accounts.

---

## Migration Steps

### 1. Update Dependencies

```bash
# Pull latest changes
git pull origin main

# Update dependencies
uv sync

# Or with pip
pip install -e .
```

### 2. Re-Authenticate Your Accounts

The credential format has changed, so you need to authenticate again:

```bash
# For each account in your .accounts.json
python scripts/auth_setup.py your-email@gmail.com
```

**Note:** Your old credential files (`.oauth2.{email}.json`) are incompatible with the new format and will be recreated.

### 3. Backup Old Credentials (Optional)

If you want to keep your old credentials as backup:

```bash
# Create backup directory
mkdir -p ~/.mcp-gsuite-backup

# Backup old credentials
cp .oauth2.*.json ~/.mcp-gsuite-backup/ 2>/dev/null || true
```

### 4. Verify Everything Works

After re-authenticating, test with MCP Inspector:

```bash
npx @modelcontextprotocol/inspector uv --directory . run mcp-gsuite-enhanced
```

Test a few tools:
- `list_calendars` - Should return your calendars
- `query_emails` - Should return recent emails

---

## What if I Have Multiple Accounts?

Re-authenticate each account individually:

```bash
python scripts/auth_setup.py work@company.com
python scripts/auth_setup.py personal@gmail.com
```

---

## Credential File Format Changes

### Old Format (oauth2client)
```json
{
  "access_token": "ya29.a0...",
  "client_id": "123...apps.googleusercontent.com",
  "client_secret": "...",
  "refresh_token": "1//...",
  "token_expiry": "2024-01-01T12:00:00Z",
  "token_uri": "https://oauth2.googleapis.com/token",
  "user_agent": null,
  "revoke_uri": "https://oauth2.googleapis.com/revoke",
  "id_token": null,
  "id_token_jwt": null,
  "token_response": {...},
  "scopes": [...],
  "token_info_uri": "https://oauth2.googleapis.com/tokeninfo",
  "invalid": false,
  "_class": "OAuth2Credentials",
  "_module": "oauth2client.client"
}
```

### New Format (google-auth)
```json
{
  "token": "ya29.a0...",
  "refresh_token": "1//...",
  "token_uri": "https://oauth2.googleapis.com/token",
  "client_id": "123...apps.googleusercontent.com",
  "client_secret": "...",
  "scopes": [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://mail.google.com/",
    "https://www.googleapis.com/auth/calendar"
  ],
  "expiry": "2024-01-01T12:00:00.000000Z"
}
```

**Key differences:**
- Simpler, cleaner format
- `access_token` → `token`
- `token_expiry` → `expiry`
- No internal class metadata
- Automatic refresh handling

---

## Benefits of This Migration

### Security
- ✅ Modern, actively maintained library
- ✅ Regular security updates
- ✅ Better token refresh handling

### Reliability
- ✅ Automatic credential refresh
- ✅ Better error messages
- ✅ Improved compatibility with Google APIs

### Developer Experience
- ✅ Type hints throughout
- ✅ Cleaner API
- ✅ Better documentation

---

## Troubleshooting

### "No module named 'oauth2client'"

**Problem:** Old code trying to import oauth2client

**Solution:** Make sure you've updated dependencies:
```bash
uv sync
# or
pip install -e .
```

### "Invalid credentials format"

**Problem:** Trying to use old credential files

**Solution:** Re-authenticate:
```bash
python scripts/auth_setup.py your-email@gmail.com
```

### "Failed to refresh credentials"

**Problem:** Refresh token expired or invalid

**Solution:** Re-authenticate to get new refresh token:
```bash
# Delete old credential file
rm .oauth2.your-email@gmail.com.json

# Re-authenticate
python scripts/auth_setup.py your-email@gmail.com
```

### Port 4100 already in use

**Problem:** Another process using the OAuth callback port

**Solution:**
```bash
# Find and kill the process
lsof -i :4100
kill <PID>

# Or use a different port (not recommended)
```

---

## Rollback (If Needed)

If you need to rollback to the old version:

```bash
# Checkout previous version
git checkout <previous-commit-hash>

# Restore old credentials
cp ~/.mcp-gsuite-backup/.oauth2.*.json .

# Reinstall old dependencies
uv sync
# or
pip install -e .
```

**Note:** We don't recommend staying on the old version as oauth2client is deprecated and unmaintained.

---

## Questions or Issues?

If you encounter any problems during migration:

1. Check the error messages carefully
2. Ensure you have the latest code: `git pull origin main`
3. Verify your `.gauth.json` file is valid
4. Try re-authenticating: `python scripts/auth_setup.py <email>`
5. Open an issue on GitHub with error details

---

## Timeline

- **Old library:** oauth2client (deprecated 2017, removed 2024)
- **New library:** google-auth (current, actively maintained)
- **Migration required:** Yes, one-time re-authentication
- **Estimated time:** 2-5 minutes per account

---

**Thank you for upgrading!** This change ensures mcp-gsuite-enhanced stays secure and compatible with modern Google APIs.
