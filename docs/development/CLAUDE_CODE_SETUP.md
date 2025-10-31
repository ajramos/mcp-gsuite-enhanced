# Setting Up mcp-gsuite-enhanced with Claude Code

**Prerequisites:** 
- ✅ Authentication completed (`uv run python scripts/auth_setup.py your@email.com`)
- ✅ `.oauth2.your@email.com.json` file exists

---

## Configuration Steps

### Step 1: Locate Your Claude Code Settings

Claude Code settings are in your home directory:

**macOS/Linux:**
```bash
~/.claude/settings.json
```

**Windows:**
```
%USERPROFILE%\.claude\settings.json
```

### Step 2: Add MCP Server Configuration

Edit `~/.claude/settings.json` and add the MCP server configuration:

```json
{
  "mcpServers": {
    "mcp-gsuite-enhanced": {
      "command": "uv",
      "args": [
        "--directory",
        "/home/rxhackk/Repositories/mcp-gsuite-enhanced",
        "run",
        "mcp-gsuite-enhanced"
      ],
      "env": {}
    }
  }
}
```

**Important:** Replace `/home/rxhackk/Repositories/mcp-gsuite-enhanced` with the actual absolute path to this repository.

### Step 3: Get Absolute Path

```bash
# Run this in the repository directory to get the absolute path
pwd
```

Copy the output and use it in the configuration above.

### Step 4: Restart Claude Code

After saving the settings file:
1. Exit Claude Code completely
2. Restart Claude Code
3. The MCP server should automatically start

### Step 5: Verify It's Working

In a new Claude Code conversation, try asking:

```
List my Google calendars
```

or

```
Show me my 5 most recent emails
```

Claude should use the MCP tools to access your Google account!

---

## Full Configuration Example

```json
{
  "mcpServers": {
    "mcp-gsuite-enhanced": {
      "command": "uv",
      "args": [
        "--directory",
        "/home/rxhackk/Repositories/mcp-gsuite-enhanced",
        "run",
        "mcp-gsuite-enhanced"
      ],
      "env": {
        "PYTHONPATH": "/home/rxhackk/Repositories/mcp-gsuite-enhanced/src"
      }
    }
  }
}
```

---

## Troubleshooting

### Server Not Starting

**Check logs:**
```bash
# macOS/Linux
tail -f ~/.claude/logs/mcp-server-mcp-gsuite-enhanced.log

# Windows
Get-Content "$env:USERPROFILE\.claude\logs\mcp-server-mcp-gsuite-enhanced.log" -Wait
```

**Common issues:**
1. **Wrong path** - Make sure the `--directory` path is absolute and correct
2. **Missing credentials** - Ensure `.oauth2.*.json` file exists
3. **Missing .accounts.json** - Must be in the repository root

### Tools Not Appearing

1. Restart Claude Code completely
2. Check the MCP server logs for errors
3. Verify the server name matches: `mcp-gsuite-enhanced`

### Permission Errors

If you get permission errors:

```bash
# Make sure credentials are in the repo directory
ls -la /home/rxhackk/Repositories/mcp-gsuite-enhanced/.oauth2.*.json
ls -la /home/rxhackk/Repositories/mcp-gsuite-enhanced/.accounts.json
```

### Testing Server Directly

Before using with Claude Code, test the server works:

```bash
# Test server starts without errors
cd /home/rxhackk/Repositories/mcp-gsuite-enhanced
uv run mcp-gsuite-enhanced
# Press Ctrl+C to stop
```

---

## Example Prompts to Try

Once configured, try these in Claude Code:

**Calendar:**
- "What's on my calendar today?"
- "Show me my meetings this week"
- "Create a meeting tomorrow at 2pm called 'Team Sync' with a Google Meet link"

**Email:**
- "Show me my unread emails"
- "Search my emails for messages about 'project alpha'"
- "Send an email to myself with subject 'Test' and body 'Testing MCP integration'"
- "What are my most recent emails from the last 3 days?"

**Advanced:**
- "Create a label called 'Important' and apply it to my 5 most recent emails"
- "Archive all emails from last week's newsletter"
- "Draft a reply to my most recent email"

---

## Configuration for Multiple Accounts

If you authenticated multiple Google accounts, Claude Code will automatically have access to all of them. The tools will ask which account to use via the `__user_id__` parameter.

Example:
```
Show me emails from my work account (work@company.com)
```

Claude will automatically use `__user_id__: "work@company.com"` when calling the tools.

---

## Next Steps

1. ✅ Configure Claude Code settings
2. ✅ Restart Claude Code
3. ✅ Test with simple prompts
4. ✅ Enjoy Google Workspace integration!

---

**Need help?** Check the logs or ask Claude Code to debug the MCP server configuration.
