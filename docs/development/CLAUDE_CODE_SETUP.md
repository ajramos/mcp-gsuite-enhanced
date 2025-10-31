# Setting Up mcp-gsuite-enhanced with Claude Code

**Prerequisites:**
- ✅ Authentication completed (`uv run python scripts/auth_setup.py your@email.com`)
- ✅ `.oauth2.your@email.com.json` file exists

---

## Configuration Steps

### Step 1: Get the Repository Path

First, get the absolute path to this repository:

```bash
# Run this in the repository directory to get the absolute path
pwd
```

Copy the output - you'll need it in the next step.

### Step 2: Add MCP Server Using CLI

Use the `claude mcp add` command to configure the server:

```bash
# Replace /path/to/mcp-gsuite-enhanced with your actual path from Step 1
claude mcp add --scope user --transport stdio mcp-gsuite-enhanced uv -- --directory /path/to/mcp-gsuite-enhanced run mcp-gsuite-enhanced
```

**Example:**
```bash
claude mcp add --scope user --transport stdio mcp-gsuite-enhanced uv -- --directory /home/rxhackk/Repositories/mcp-gsuite-enhanced run mcp-gsuite-enhanced
```

This command will:
- ✅ Add the MCP server to your user configuration (`~/.claude.json`)
- ✅ Set up the correct command and arguments
- ✅ Make the server available to all Claude Code sessions

### Step 3: Verify Installation

Check that the MCP server is configured and connected:

```bash
claude mcp list
```

You should see:
```
Checking MCP server health...

mcp-gsuite-enhanced: uv --directory /path/to/mcp-gsuite-enhanced run mcp-gsuite-enhanced - ✓ Connected
```

### Step 4: Test It's Working

Open Claude Code and try asking:

```
List my Google calendars
```

or

```
Show me my 5 most recent emails
```

Claude should use the MCP tools to access your Google account!

---

## Managing Your MCP Server

### View Configured Servers

```bash
claude mcp list
```

This shows all configured MCP servers and their health status.

### Remove the Server

If you need to remove the MCP server:

```bash
claude mcp remove mcp-gsuite-enhanced
```

### Update Configuration

To update the server configuration (e.g., change the path):
1. Remove the existing server: `claude mcp remove mcp-gsuite-enhanced`
2. Add it again with the new configuration using `claude mcp add`

---

## Troubleshooting

### Server Not Showing as Connected

Check the server status:
```bash
claude mcp list
```

If it shows as not connected:

**Common issues:**
1. **Wrong path** - Make sure the `--directory` path is absolute and correct
2. **Missing credentials** - Ensure `.oauth2.*.json` file exists
3. **Missing .accounts.json** - Must be in the repository root
4. **uv not in PATH** - Ensure `uv` is installed and accessible

**Check logs:**
```bash
# macOS/Linux
tail -f ~/.claude/logs/mcp-server-mcp-gsuite-enhanced.log

# Windows
Get-Content "$env:USERPROFILE\.claude\logs\mcp-server-mcp-gsuite-enhanced.log" -Wait
```

### Tools Not Appearing in Claude Code

1. Verify the server is connected: `claude mcp list`
2. Check the MCP server logs for errors
3. Restart Claude Code if needed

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

1. ✅ Add MCP server using `claude mcp add`
2. ✅ Verify it's connected with `claude mcp list`
3. ✅ Test with simple prompts in Claude Code
4. ✅ Enjoy Google Workspace integration!

---

## Configuration File Locations

**MCP Server Configuration:**
- Stored in `~/.claude.json` (user scope)
- Managed via `claude mcp add/remove` commands
- **Do not** manually edit `~/.claude/settings.json` for MCP servers (deprecated)

**Project Settings:**
- `.claude/settings.local.json` - Project-specific permissions and settings
- Does not support `mcpServers` field - use global configuration instead

---

**Need help?** Check the logs or ask Claude Code to debug the MCP server configuration.
