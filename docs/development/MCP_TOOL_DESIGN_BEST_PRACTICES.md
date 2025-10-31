# MCP Tool Design Best Practices

## Token Limit Management

### Problem
MCP tools that return large amounts of data can exceed Claude Code's token limits (25,000 tokens per tool response), causing errors and degraded user experience.

### Best Practices

#### 1. Always Include Result Limiting Parameters
Every tool that returns a list of items MUST include a `max_results` parameter:

```python
"max_results": {
    "type": "integer",
    "description": "Maximum number of items to retrieve (1-500)",
    "minimum": 1,
    "maximum": 500,
    "default": 10  # Conservative default
}
```

#### 2. Use Conservative Defaults
- **Default to 10-25 items** for general queries (not 100+)
- Users can always request more if needed
- Prevents token overflow in 99% of cases
- Example: `query_emails` now defaults to 10 emails instead of 100

#### 3. Return Minimal Data by Default
- Don't parse email body for list operations (only metadata)
- Only fetch full content when specifically requested via dedicated tools
- Use summary views vs. full detail modes

#### 4. Provide Specialized Tools
Rather than one generic tool, provide specific variants:
- `query_emails` - General search with conservative limits
- `get_unread_emails` - Specific use case with appropriate defaults
- `get_email_by_id` - Full details for a single item

#### 5. Document Token Implications
Clearly document in tool descriptions when a tool might return large amounts of data.

## DRY Principle for Tool Registration

### Problem
Duplicating tool schemas in both the tool handler AND the server registration leads to:
- Schema drift (handler and registration don't match)
- Missing parameters in exposed schemas
- Maintenance burden (500+ lines of duplicated code)

### Solution
**Single Source of Truth**: Define tool schemas once in handlers, use them everywhere.

#### Before (❌ Wrong)
```python
# In server.py - Manual duplication
@server.list_tools()
async def handle_list_tools():
    tools = [
        types.Tool(
            name="query_emails",
            description="Search and query emails",
            inputSchema={
                # 20+ lines of schema...
                # Missing max_results parameter!
            }
        ),
        # ... 500+ more lines
    ]
    return tools
```

#### After (✅ Correct)
```python
# In server.py - Use handler definitions
@server.list_tools()
async def handle_list_tools():
    from .tools_calendar import TOOL_HANDLERS as CALENDAR_HANDLERS
    from .tools_gmail import TOOL_HANDLERS as GMAIL_HANDLERS

    all_handlers = {**CALENDAR_HANDLERS, **GMAIL_HANDLERS}

    tools = []
    for handler_class in all_handlers.values():
        handler = handler_class()
        tools.append(handler.get_tool_description())

    return tools
```

### Benefits
- ✅ Reduced from 625 lines to 19 lines
- ✅ Schemas always match implementations
- ✅ Parameters can't be forgotten
- ✅ Single place to update tool definitions
- ✅ Easier to maintain and test

## Implementation Checklist

When creating a new MCP tool that returns lists:

- [ ] Include `max_results` parameter with conservative default (10-25)
- [ ] Set minimum and maximum bounds
- [ ] Return minimal data in list views
- [ ] Provide separate tool for full details
- [ ] Define schema in handler's `get_tool_description()`
- [ ] Export handler in `TOOL_HANDLERS` registry
- [ ] Test with various result sizes
- [ ] Document token implications

## Related Changes

### Phase 1 Improvements
- Updated `query_emails` default from 100 to 10 emails
- Refactored `server.py` to use DRY principle
- Removed 500+ lines of duplicated schema code
- Fixed schema drift between handlers and registration

### Files Modified
- `src/mcp_gsuite/tools_gmail.py` - Updated QueryEmailsToolHandler
- `src/mcp_gsuite/server.py` - Refactored handle_list_tools()
- `docs/development/MCP_TOOL_DESIGN_BEST_PRACTICES.md` - This document

## Testing

To verify proper token limits:

```bash
# Should return 10 emails by default (not 100)
# Use mcp__mcp-gsuite-enhanced__query_emails without max_results

# Should allow override
# Use mcp__mcp-gsuite-enhanced__query_emails with max_results: 50
```

## References
- [MCP Specification](https://modelcontextprotocol.io/)
- [Claude Code Token Limits](https://docs.anthropic.com/claude/docs)
- Issue: Query emails exceeded 25,000 token limit with default settings
