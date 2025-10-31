import logging
import sys
import asyncio
import json
from typing import Any
import traceback

from mcp.server.models import InitializationOptions
import mcp.types as types
from mcp.server import NotificationOptions, Server
import mcp.server.stdio

from . import gauth
from . import tools_gmail
from . import tools_calendar

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def main():
    # Initialize the server
    server = Server("mcp-gsuite")
    
    # Log platform and account info
    logger.info(sys.platform)
    accounts = gauth.get_account_info()
    for account in accounts:
        creds = gauth.get_stored_credentials(user_id=account.email)
        if creds:
            logger.info(f"found credentials for {account.email}")
    logger.info(f"Available accounts: {', '.join([a.email for a in accounts])}")

    @server.list_tools()
    async def handle_list_tools() -> list[types.Tool]:
        """List available tools using DRY principle - get schemas from handlers."""
        logger.info("Listing tools")

        # Import tool handlers
        from .tools_calendar import TOOL_HANDLERS as CALENDAR_HANDLERS
        from .tools_gmail import TOOL_HANDLERS as GMAIL_HANDLERS

        # Combine all tool handlers
        all_handlers = {**CALENDAR_HANDLERS, **GMAIL_HANDLERS}

        # Generate tool descriptions from handlers
        tools = []
        for handler_name, handler_class in all_handlers.items():
            handler = handler_class()
            tools.append(handler.get_tool_description())

        return tools

    @server.call_tool()
    async def handle_call_tool(
        name: str, arguments: dict | None
    ) -> list[types.TextContent | types.ImageContent | types.EmbeddedResource]:
        """Handle tool calls."""
        logger.info(f"call_tool: {name} with arguments: {arguments}")
        
        try:
            if not isinstance(arguments, dict):
                raise RuntimeError("arguments must be dictionary")
            
            if "__user_id__" not in arguments:
                raise RuntimeError("__user_id__ argument is missing")

            user_id = arguments["__user_id__"]
            
            # Verify authentication
            accounts = gauth.get_account_info()
            if user_id not in [a.email for a in accounts]:
                raise RuntimeError(f"Account for email: {user_id} not specified in .accounts.json")

            # Get credentials (automatically refreshes if expired)
            credentials = gauth.get_stored_credentials(user_id=user_id)
            if not credentials:
                raise RuntimeError(f"No credentials found for {user_id}. Please run: python scripts/auth_setup.py {user_id}")

            # Handle different tools using registry
            from .tools_calendar import (
                ListCalendarsToolHandler, GetCalendarEventsToolHandler, 
                CreateCalendarEventToolHandler, DeleteCalendarEventToolHandler,
                UpdateCalendarEventToolHandler
            )
            from .tools_gmail import (
                QueryEmailsToolHandler, GetEmailByIdToolHandler, 
                CreateDraftToolHandler, DeleteDraftToolHandler,
                ReplyEmailToolHandler, GetAttachmentToolHandler,
                BulkGetEmailsByIdsToolHandler, BulkSaveAttachmentsToolHandler,
                SendEmailToolHandler, ListDraftsToolHandler, GetUnreadEmailsToolHandler,
                MarkEmailReadToolHandler, TrashEmailToolHandler, ListLabelsToolHandler,
                CreateLabelToolHandler, ApplyLabelToolHandler, RemoveLabelToolHandler,
                ArchiveEmailToolHandler, BatchArchiveEmailsToolHandler, 
                ListArchivedEmailsToolHandler, RestoreEmailToInboxToolHandler, DeleteLabelToolHandler
            )
            
            # Tool handler registry
            tool_handlers = {
                "list_calendars": ListCalendarsToolHandler,
                "get_calendar_events": GetCalendarEventsToolHandler,
                "create_calendar_event": CreateCalendarEventToolHandler,
                "delete_calendar_event": DeleteCalendarEventToolHandler,
                "update_calendar_event": UpdateCalendarEventToolHandler,
                "query_emails": QueryEmailsToolHandler,
                "get_email_by_id": GetEmailByIdToolHandler,
                "create_draft": CreateDraftToolHandler,
                "delete_draft": DeleteDraftToolHandler,
                "reply_email": ReplyEmailToolHandler,
                "get_attachment": GetAttachmentToolHandler,
                "bulk_get_emails": BulkGetEmailsByIdsToolHandler,
                "bulk_save_attachments": BulkSaveAttachmentsToolHandler,
                # Step 2 additions
                "send_email": SendEmailToolHandler,
                "list_drafts": ListDraftsToolHandler,
                "get_unread_emails": GetUnreadEmailsToolHandler,
                # Advanced Gmail management tools
                "mark_email_read": MarkEmailReadToolHandler,
                "trash_email": TrashEmailToolHandler,
                "list_labels": ListLabelsToolHandler,
                "create_label": CreateLabelToolHandler,
                "apply_label": ApplyLabelToolHandler,
                "remove_label": RemoveLabelToolHandler,
                "archive_email": ArchiveEmailToolHandler,
                "batch_archive_emails": BatchArchiveEmailsToolHandler,
                "list_archived_emails": ListArchivedEmailsToolHandler,
                "restore_email_to_inbox": RestoreEmailToInboxToolHandler,
                "delete_label": DeleteLabelToolHandler,
            }
            
            if name in tool_handlers:
                handler_class = tool_handlers[name]
                handler = handler_class()
                return handler.run_tool(arguments)
            else:
                raise ValueError(f"Unknown tool: {name}")
                
        except Exception as e:
            logger.error(traceback.format_exc())
            logger.error(f"Error during call_tool: {str(e)}")
            raise RuntimeError(f"Caught Exception. Error: {str(e)}")

    # Start the server
    logger.info("Starting MCP GSuite server...")
    
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="mcp-gsuite",
                server_version="0.4.1",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )