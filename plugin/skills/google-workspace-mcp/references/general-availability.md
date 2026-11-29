# General availability (2026-11-24)

Google made the Workspace MCP servers generally available on 2026-11-24 for
Gmail, Drive, Docs, Sheets, Slides, Calendar, Chat and Tasks. People, Universal
Search and Classroom stay in preview. Source: Google's GA notice to the
Developer Preview Program and
[Configure the Google Workspace MCP servers](https://developers.google.com/workspace/guides/configure-mcp-servers)
(last updated 2026-11-24).

## Dates

| Date | What changes |
|---|---|
| 2026-11-24 | OAuth clients calling Workspace MCP must have **Use this client for an AI-powered agent** selected. New GA tools and servers (Tasks, Gmail `send_message`, Drive `trash_file`) require form elicitation on `/mcp/v1`. |
| 2027-02-01 | Form elicitation required for the tools that existed in preview (Gmail, Drive, Docs, Sheets, Slides, Calendar, Chat); clients without it get `MissingRequiredClientCapability`. Updated Workspace AI Tools Addendum takes effect; agents must use Workspace MCP (or the Workspace CLI) where it covers the API. |
| 2027-04-01 | Standard Tier limits enforced on all projects; Scaled Tier billing starts. |

## The four requirements, and where this setup stands

### 1. The OAuth client is marked as an AI-powered agent

Clients without the setting get "a generic invalid token error" (the guide's
known issues). The setting **cannot be turned off** once enabled, so a client
that also serves non-agent features needs a separate client for the agent.

Checked 2026-11-24: the `claude-workspace-mcp` Web application client in
`comglitn` shows the box ticked after a fresh page load. Its redirect URIs are
`http://localhost:8765/callback`, `https://claude.ai/api/mcp/auth_callback`,
`https://antigravity.google/oauth-callback` and `http://localhost:3118/callback`.
New setups tick it when creating the client (`console-setup.md` §3).

### 2. Agent traffic goes through MCP

Covered: Claude Code reaches Workspace only through the MCP servers. Standard
Tier is free, with 5,000 requests per day per project per MCP service (the
notice's figure; not measured here).

### 3. Form elicitation

Workspace MCP asks for confirmation before high-impact actions (sending or
sharing, editing shared files, creating events, moving to trash) with a
`resultType: "input_required"` form, and blocks permanent deletion.

Claude Code's MCP documentation states it declares
`elicitation: {form: {}, url: {}}` on connections to the HTTP servers in a
user's Claude Code configuration, from v2.1.287, and that elicitation dialogs
appear without configuration. This machine runs 2.1.331. **Not yet observed
here:** a Workspace confirmation prompt reaching Claude Code, and what a
headless `claude -p` run does with one. The read-only calls in `mcp_test.sh`
are not among the gated actions.

### 4. Terms

Enabling the MCP services means accepting the Workspace AI Tools Addendum and
the Workspace APIs User Data and Developer Policy: no storing raw Workspace
data, no training or ads on it, and deleting cached or derived data within the
retention window and when access is revoked.

## Server and scope changes

| Change | Applied in |
|---|---|
| New server `tasks`, `https://tasksmcp.googleapis.com/mcp/v1`, API `tasks.googleapis.com`, service `tasksmcp.googleapis.com`, scopes `tasks.readonly`, `tasks`, 9 tools | `claude_setup.sh`, `.gemini/settings.json`, every script's server list, `bootstrap.sh` and `init.sh` |
| Gmail adds `gmail.modify` | pinned scopes, consent screen |
| Calendar adds `calendar.events` | pinned scopes, consent screen |
| Chat adds `chat.users.spacesettings` | pinned scopes, consent screen |
| Gmail adds `gmail.settings.basic`, for `create_filter` only (in the guide by 2026-11-29) | pinned scopes; on 2026-11-29 Google granted it with the Internal consent screen not yet listing it (tokeninfo shows all four Gmail scopes) |

Since 2026-11-29 `claude_setup.sh` pins every scope each server advertises (`scopes_supported`), 56 distinct, a superset of these; Google granted all 56 with the Internal consent screen listing only the guide's. The guide's set alone is 27 distinct scopes across the nine servers. 26 checked 2026-11-24 on
the Data Access page (both pages of the sensitive table): all 26 present, plus
`calendar.readonly` for the separate Universal Search setup.

`gmail.modify` and `calendar.events` are write scopes: with them Gmail's
trash, spam and label tools and Calendar's create, update and delete tools
work, subject to the confirmation prompts above.

## Refresh tokens: the guide's new advice, not re-tested

The guide now has a "Repeated hourly sign-in prompts" section: Web application
clients default to online access, and a client gets a refresh token by
requesting `access_type=offline` **or the OIDC `offline_access` scope
alongside at least one API scope**, with `prompt=consent` when the app was
already authorized. Desktop app clients default to offline access.

`known-issues.md` §1 measured on 2026-10-06 that Google rejected
`gmail.readonly offline_access` with `invalid_scope`. Whether that changed at
GA has not been re-measured. If `offline_access` is now accepted, pinning it in
`oauth.scopes` would let Claude Code receive refresh tokens; test it on one
server before changing the scripts.
