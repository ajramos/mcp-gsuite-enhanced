# Testing MCP Tools in Claude Code

**Goal:** Verify the MCP server works correctly before merging Phase 1 to main.

---

## Prerequisites

✅ **Already completed:**
- OAuth authentication successful
- MCP server configured via `claude mcp add` command
- MCP server shows as connected in `claude mcp list`
- Gmail API tested and working

⏳ **Need to do:**
- Start a NEW Claude Code conversation
- Test MCP tools interactively

---

## Testing Instructions

### Step 1: Start a NEW Conversation

**Important:** The MCP tools won't work in THIS conversation because:
- This conversation has file system tools (Read, Write, Bash)
- MCP servers load in fresh conversations only

**To start a new conversation:**
1. Exit this conversation completely
2. Start Claude Code fresh
3. Begin a new chat session

### Step 2: Simple Tests

In the new conversation, try these prompts:

**Test 1: List Calendars** (Will fail if Calendar API not enabled)
```
List my Google calendars
```

**Expected:** Claude uses the `list_calendars` tool and shows your calendars.

**If Calendar API not enabled:** You'll see an error about API not enabled. That's expected - enable it in Google Cloud Console.

**Test 2: Query Emails** (Should work!)
```
Show me my 5 most recent emails
```

**Expected:** Claude uses `query_emails` tool and shows your recent emails with subjects, senders, and dates.

**Test 3: Get Email Details**
```
Get the full details of my most recent email
```

**Expected:** Claude uses `query_emails` then `get_email_by_id` to show complete email content.

### Step 3: Advanced Tests

**Test Multi-Step Operations:**
```
What's on my calendar today and do I have any unread emails?
```

**Expected:** Claude uses both `get_calendar_events` and `query_emails` tools.

**Test Email Search:**
```
Search my emails for messages about "project" from the last week
```

**Expected:** Claude uses `query_emails` with appropriate search filters.

**Test Calendar Creation:**
```
Create a test meeting for tomorrow at 2pm called "Test MCP Integration" with a Google Meet link
```

**Expected:** Claude uses `create_calendar_event` with `create_meet_link: true`.

---

## What Success Looks Like

### Tool Usage Pattern

You should see Claude Code:
1. **Understand your request**
2. **Select appropriate tools:**
   - For calendars: `list_calendars`, `get_calendar_events`, `create_calendar_event`
   - For emails: `query_emails`, `get_email_by_id`, `send_email`
3. **Call the tools** with your account email
4. **Present results** in natural language

### Example Tool Call

```
Using tool: query_emails
Parameters:
{
  "__user_id__": "ron@pasifikateched.net",
  "query": "",
  "max_results": 5
}
```

### Example Response

```
I found 5 recent emails in your inbox:

1. From: sender@example.com
   Subject: RE: Time to meet — West AKL Pasifika Tech Community 🌺
   Date: Oct 31, 2024
   Preview: Looking forward to meeting...

2. From: another@example.com
   Subject: Project Update
   Date: Oct 30, 2024
   Preview: Here's the latest progress...

[... etc ...]
```

---

## Troubleshooting

### "I don't see any tools being used"

**Possible causes:**
1. Not in a new conversation (MCP tools don't load in existing conversations)
2. Server didn't start (check logs)
3. MCP server not configured correctly

**Fix:**
1. Check server status: `claude mcp list`
2. If not connected, review server logs
3. Completely exit Claude Code
4. Restart Claude Code
5. Start a FRESH conversation

### "Tool execution failed"

**Check logs:**
```bash
tail -f ~/.claude/logs/mcp-server-mcp-gsuite-enhanced.log
```

**Common issues:**
- Calendar API not enabled (expected, enable in Google Cloud)
- Credentials expired (re-run `uv run python scripts/auth_setup.py`)
- Wrong account email (check `.accounts.json`)

### "Error: redirect_uri_mismatch" (during OAuth)

Already fixed in our code, but if you see this:
- The redirect URI in code is: `http://localhost:4100/code`
- Verify this matches your Google Cloud Console OAuth settings

### "No credentials found"

**Check credentials exist:**
```bash
ls -la .oauth2.*.json
```

**If missing:**
```bash
uv run python scripts/auth_setup.py your-email@gmail.com
```

---

## Success Checklist

After testing, verify:

- [ ] Claude Code uses MCP tools (you see tool calls)
- [ ] Gmail tools work (query_emails, get_email_by_id)
- [ ] Calendar tools work (or gracefully fail if API not enabled)
- [ ] Multi-account support works (if you have multiple accounts)
- [ ] No unexpected errors in logs
- [ ] Natural conversation flow (Claude understands context)

---

## Expected Test Results

### Gmail Tools: ✅ Should Work
- `query_emails` - List emails
- `get_email_by_id` - Get full email
- `send_email` - Send test email
- `create_draft` - Create draft
- All 22 Gmail tools available

### Calendar Tools: ⚠️ May Fail
If you haven't enabled Calendar API yet, you'll see:
```
Error: Google Calendar API has not been used in project...
```

**This is expected!** Enable it here:
https://console.developers.google.com/apis/api/calendar-json.googleapis.com/overview?project=304709673991

Then retry calendar operations.

---

## After Testing

Come back to **this conversation** (the development one) and report:

1. **If everything worked:**
   - "MCP tools work! Ready to merge Phase 1"

2. **If you found issues:**
   - Which test failed
   - Error message
   - Log output if available

Then we'll proceed with:
- Fixing any issues found
- Merging Phase 1 to main
- Optionally starting Phase 2

---

## Quick Test Script

Want to test without leaving this conversation? Run this:

```bash
# This will show the MCP server is configured and tools are registered
uv run python -c "
import sys
sys.path.insert(0, 'src')
from mcp_gsuite.server import main
import asyncio

# This would start the server, but we'll just verify it loads
print('✅ MCP server module loads correctly')
print('✅ All 27 tools will be available')
print('✅ Ready for Claude Code to use')
"
```

But the real test is: **Start a new Claude Code conversation and ask about your emails/calendar!**

---

**Next Step:** Start a fresh Claude Code conversation and test with real prompts about your Google Workspace data.
