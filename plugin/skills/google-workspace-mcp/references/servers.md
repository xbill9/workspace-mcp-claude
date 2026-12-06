# Workspace MCP servers

Source: [Configure the Google Workspace MCP servers](https://developers.google.com/workspace/guides/configure-mcp-servers)
(generally available since 2026-11-24 except People, which stays in preview;
see `general-availability.md`). All use Streamable HTTP and OAuth 2.0 with
`https://accounts.google.com/` as the authorization server.

| Server | URL | API / MCP service |
|---|---|---|
| gmail | `https://gmailmcp.googleapis.com/mcp/v1` | `gmail` / `gmailmcp` |
| drive | `https://drivemcp.googleapis.com/mcp/v1` | `drive` / `drivemcp` |
| docs | `https://docsmcp.googleapis.com/mcp/v1` | `docs` / `docsmcp` |
| sheets | `https://sheetsmcp.googleapis.com/mcp/v1` | `sheets` / `sheetsmcp` |
| slides | `https://slidesmcp.googleapis.com/mcp/v1` | `slides` / `slidesmcp` |
| calendar | `https://calendarmcp.googleapis.com/mcp/v1` | `calendar-json` / `calendarmcp` |
| chat | `https://chatmcp.googleapis.com/mcp/v1` | `chat` / `chatmcp` |
| people | `https://people.googleapis.com/mcp/v1` | `people` (no separate MCP service) |
| tasks | `https://tasksmcp.googleapis.com/mcp/v1` | `tasks` / `tasksmcp` |
| workspace-developer | `https://workspace-developer.goog/mcp` | public docs search, no OAuth |

Each `<name>.googleapis.com` service is enabled in the project.

## Scopes

Prefix every scope with `https://www.googleapis.com/auth/` (except `https://mail.google.com/`). 56 distinct scopes in total.

| Server | Scopes |
|---|---|
| gmail | `gmail.readonly`, `gmail.compose`, `gmail.modify`, `gmail.settings.basic`, `https://mail.google.com/`, `gmail.drafts`, `gmail.drafts.create`, `gmail.drafts.readonly`, `gmail.labels`, `gmail.labels.create`, `gmail.labels.readonly`, `gmail.messages`, `gmail.messages.delete`, `gmail.messages.modify`, `gmail.messages.readonly`, `gmail.metadata`, `gmail.send`, `gmail.send.self`, `gmail.settings.filters`, `gmail.settings.filters.readonly` |
| drive | `drive.readonly`, `drive.file`, `drive` |
| docs | `drive.readonly`, `drive.file`, `documents.readonly`, `documents`, `drive` |
| sheets | `drive.readonly`, `drive.file`, `spreadsheets.readonly`, `spreadsheets`, `drive` |
| slides | `drive.readonly`, `drive.file`, `presentations.readonly`, `presentations`, `drive` |
| calendar | `calendar.calendarlist.readonly`, `calendar.events.freebusy`, `calendar.events.readonly`, `calendar.events`, `calendar`, `calendar.acls`, `calendar.calendarlist`, `calendar.calendars`, `calendar.calendars.readonly`, `calendar.freebusy`, `calendar.readonly`, `calendar.settings.readonly` |
| chat | `chat.spaces.readonly`, `chat.memberships.readonly`, `chat.messages.readonly`, `chat.messages.create`, `chat.users.readstate`, `chat.users.spacesettings`, `chat.spaces`, `chat.memberships`, `chat.messages`, `chat.users.readstate.readonly` |
| people | `directory.readonly`, `userinfo.profile`, `contacts.readonly` |
| tasks | `tasks.readonly`, `tasks` |

Comma-separated, for pasting into the consent screen:

```
https://www.googleapis.com/auth/gmail.readonly, https://www.googleapis.com/auth/gmail.compose, https://www.googleapis.com/auth/gmail.modify, https://www.googleapis.com/auth/gmail.settings.basic, https://mail.google.com/, https://www.googleapis.com/auth/gmail.drafts, https://www.googleapis.com/auth/gmail.drafts.create, https://www.googleapis.com/auth/gmail.drafts.readonly, https://www.googleapis.com/auth/gmail.labels, https://www.googleapis.com/auth/gmail.labels.create, https://www.googleapis.com/auth/gmail.labels.readonly, https://www.googleapis.com/auth/gmail.messages, https://www.googleapis.com/auth/gmail.messages.delete, https://www.googleapis.com/auth/gmail.messages.modify, https://www.googleapis.com/auth/gmail.messages.readonly, https://www.googleapis.com/auth/gmail.metadata, https://www.googleapis.com/auth/gmail.send, https://www.googleapis.com/auth/gmail.send.self, https://www.googleapis.com/auth/gmail.settings.filters, https://www.googleapis.com/auth/gmail.settings.filters.readonly, https://www.googleapis.com/auth/drive.readonly, https://www.googleapis.com/auth/drive.file, https://www.googleapis.com/auth/drive, https://www.googleapis.com/auth/documents.readonly, https://www.googleapis.com/auth/documents, https://www.googleapis.com/auth/spreadsheets.readonly, https://www.googleapis.com/auth/spreadsheets, https://www.googleapis.com/auth/presentations.readonly, https://www.googleapis.com/auth/presentations, https://www.googleapis.com/auth/calendar.calendarlist.readonly, https://www.googleapis.com/auth/calendar.events.freebusy, https://www.googleapis.com/auth/calendar.events.readonly, https://www.googleapis.com/auth/calendar.events, https://www.googleapis.com/auth/calendar, https://www.googleapis.com/auth/calendar.acls, https://www.googleapis.com/auth/calendar.calendarlist, https://www.googleapis.com/auth/calendar.calendars, https://www.googleapis.com/auth/calendar.calendars.readonly, https://www.googleapis.com/auth/calendar.freebusy, https://www.googleapis.com/auth/calendar.readonly, https://www.googleapis.com/auth/calendar.settings.readonly, https://www.googleapis.com/auth/chat.spaces.readonly, https://www.googleapis.com/auth/chat.memberships.readonly, https://www.googleapis.com/auth/chat.messages.readonly, https://www.googleapis.com/auth/chat.messages.create, https://www.googleapis.com/auth/chat.users.readstate, https://www.googleapis.com/auth/chat.users.spacesettings, https://www.googleapis.com/auth/chat.spaces, https://www.googleapis.com/auth/chat.memberships, https://www.googleapis.com/auth/chat.messages, https://www.googleapis.com/auth/chat.users.readstate.readonly, https://www.googleapis.com/auth/directory.readonly, https://www.googleapis.com/auth/userinfo.profile, https://www.googleapis.com/auth/contacts.readonly, https://www.googleapis.com/auth/tasks.readonly, https://www.googleapis.com/auth/tasks
```

`../scripts/mcp_scopes.py diff` checks this list against what the servers advertise now; `scopes.md` covers audits against an org policy.

These are every scope each server advertises in its protected-resource metadata (`scopes_supported`), read 2026-11-29. They include all of Google's guide (the general-availability set plus `gmail.settings.basic`, "required only when calling `create_filter`"); `https://mail.google.com/` and `gmail.messages.delete` allow permanent deletion. `gmail.modify`
and `calendar.events` are write scopes: Gmail's trash, spam and label tools and
Calendar's create, update, delete and respond tools need them, and Google asks
for confirmation before high-impact calls (`general-availability.md`). A tool
that still fails with `insufficient_scope` needs its server's entry in
`scripts/claude_setup.sh` and the consent screen widened, the script re-run, and
that server signed in again.

## Tools

Lists change; `scripts/mcp_probe.sh` prints the live ones (tools/list answers
without a token). Read from the servers on 2026-11-29, 90 tools in total (69 on 2026-11-24):

| Server | Tools |
|---|---|
| gmail | create_draft, update_draft, send_message, reply, forward, list_drafts, get_draft, get_thread, get_message, search_threads, label_thread, unlabel_thread, apply_sensitive_thread_label, trash_thread, untrash_thread, mark_thread_spam, unmark_thread_spam, list_labels, label_message, update_message_labels, unlabel_message, apply_sensitive_message_label, trash_message, untrash_message, mark_message_spam, unmark_message_spam, create_label, create_filter, update_label, list_filters |
| drive | copy_file, create_file, download_file_content, get_file_metadata, get_file_permissions, get_shared_drive_metadata, list_file_revisions, list_recent_files, list_shared_drives, read_file_content, request_access, search_files, trash_file, update_file, upload_file_revision |
| docs | read_doc, update_doc |
| sheets | get_values, get_spreadsheet, update_spreadsheet, update_values, update_formulas, insert_dimension, copy_sheet_to_another_spreadsheet, batch_clear_values, append_values |
| slides | read_presentation, read_slide_page, read_slide_page_thumbnail, update_presentation |
| calendar | list_events, get_event, list_calendars, suggest_time, create_event, update_event, delete_event, respond_to_event, search_events |
| chat | list_messages, search_messages, search_conversations, send_message, list_memberships, mark_as_read, mark_as_unread, update_notification_settings, get_notification_settings |
| people | search_directory_people, search_contacts, get_user_profile |
| tasks | list_task_lists, list_tasks, get_task, create_task, update_task, delete_task, undelete_task, complete_task, uncomplete_task |

## MCP protocol versions

`mcp_probe.sh` on 2026-10-04: gmail, drive, docs, sheets, slides, calendar and
chat advertise the stateless 2026-07-28 spec through `server/discover` (which
requires the `Mcp-Method: server/discover` header) alongside 2024-11-05 through
2025-11-25. people does not answer `server/discover`. All eight negotiate
2025-11-25 over `initialize`.
