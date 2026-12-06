#!/bin/bash

# Register the Google Workspace remote MCP servers with Claude Code.
#
# Claude Code keeps the OAuth client secret in its credential store, never in
# .mcp.json, so the servers are added with `claude mcp add-json --client-secret`
# rather than from a checked-in config file.
#
#   claude_setup.sh [server ...]   (default: all nine, plus workspace-developer)
#
# A server whose registration is already what this script would write is
# left alone, so its sign-in survives; re-registering a server clears its
# token. Naming servers limits the run to those. FORCE=1 re-registers even
# unchanged servers (needed after a new client secret, which cannot be compared).
#
# Environment (all optional):
#   CLIENT_ID, CLIENT_SECRET  OAuth web client (default: ~/client_id.txt, ~/client_secret.txt)
#   CALLBACK_PORT             local OAuth callback port (default: 8765)
#   MCP_SCOPE                 user | local | project (default: user)
#   AUTH_METADATA_URL         OAuth metadata that asks Google for offline access, so
#                             sign-ins get a refresh token. Default: ~/oauth_metadata_url.txt
#                             (a self-hosted copy from oauth_metadata.sh), else the copy in
#                             this repository on GitHub. "none": sign-ins last an hour.
#   FORCE                     1: re-register servers whose registration is unchanged
#
# The OAuth client must list http://localhost:$CALLBACK_PORT/callback
# under Authorized redirect URIs.

if ! command -v claude > /dev/null 2>&1; then
    echo "Error: claude (Claude Code) not found on PATH."
    exit 1
fi

CLIENT_ID=${CLIENT_ID:-$(cat "$HOME/client_id.txt" 2>/dev/null)}
CLIENT_SECRET=${CLIENT_SECRET:-$(cat "$HOME/client_secret.txt" 2>/dev/null)}
CALLBACK_PORT=${CALLBACK_PORT:-8765}
MCP_SCOPE=${MCP_SCOPE:-user}
REPO_METADATA_URL=https://raw.githubusercontent.com/xbill9/workspace-mcp-claude/main/plugin/oauth/google-offline.json
AUTH_METADATA_URL=${AUTH_METADATA_URL:-$(cat "$HOME/oauth_metadata_url.txt" 2>/dev/null)}
AUTH_METADATA_URL=${AUTH_METADATA_URL:-$REPO_METADATA_URL}
[ "$AUTH_METADATA_URL" = none ] && AUTH_METADATA_URL=""

if [ -z "$CLIENT_ID" ] || [ -z "$CLIENT_SECRET" ]; then
    echo "Error: OAuth client not set. Run bootstrap.sh with the client JSON the console downloads."
    exit 1
fi

G=https://www.googleapis.com/auth

# name|url|scopes: Google's guide (configure-mcp-servers) plus every scope the server
# advertises in its protected-resource metadata (scopes_supported), read 2026-11-29
SERVERS=(
    "gmail|https://gmailmcp.googleapis.com/mcp/v1|$G/gmail.readonly $G/gmail.compose $G/gmail.modify $G/gmail.settings.basic https://mail.google.com/ $G/gmail.drafts $G/gmail.drafts.create $G/gmail.drafts.readonly $G/gmail.labels $G/gmail.labels.create $G/gmail.labels.readonly $G/gmail.messages $G/gmail.messages.delete $G/gmail.messages.modify $G/gmail.messages.readonly $G/gmail.metadata $G/gmail.send $G/gmail.send.self $G/gmail.settings.filters $G/gmail.settings.filters.readonly"
    "drive|https://drivemcp.googleapis.com/mcp/v1|$G/drive.readonly $G/drive.file $G/drive"
    "docs|https://docsmcp.googleapis.com/mcp/v1|$G/drive.readonly $G/drive.file $G/documents.readonly $G/documents $G/drive"
    "sheets|https://sheetsmcp.googleapis.com/mcp/v1|$G/drive.readonly $G/drive.file $G/spreadsheets.readonly $G/spreadsheets $G/drive"
    "slides|https://slidesmcp.googleapis.com/mcp/v1|$G/drive.readonly $G/drive.file $G/presentations.readonly $G/presentations $G/drive"
    "calendar|https://calendarmcp.googleapis.com/mcp/v1|$G/calendar.calendarlist.readonly $G/calendar.events.freebusy $G/calendar.events.readonly $G/calendar.events $G/calendar $G/calendar.acls $G/calendar.calendarlist $G/calendar.calendars $G/calendar.calendars.readonly $G/calendar.freebusy $G/calendar.readonly $G/calendar.settings.readonly"
    "chat|https://chatmcp.googleapis.com/mcp/v1|$G/chat.spaces.readonly $G/chat.memberships.readonly $G/chat.messages.readonly $G/chat.messages.create $G/chat.users.readstate $G/chat.users.spacesettings $G/chat.spaces $G/chat.memberships $G/chat.messages $G/chat.users.readstate.readonly"
    "people|https://people.googleapis.com/mcp/v1|$G/directory.readonly $G/userinfo.profile $G/contacts.readonly"
    "tasks|https://tasksmcp.googleapis.com/mcp/v1|$G/tasks.readonly $G/tasks"
)

echo "Adding Workspace MCP servers to Claude Code (scope: $MCP_SCOPE)"
echo "Redirect URI required on the OAuth client: http://localhost:$CALLBACK_PORT/callback"
if [ -n "$AUTH_METADATA_URL" ]; then
    echo "Refresh tokens: on (authServerMetadataUrl $AUTH_METADATA_URL)"
    METADATA=$(printf ',"authServerMetadataUrl":"%s"' "$AUTH_METADATA_URL")
else
    echo "Refresh tokens: off; sign-ins last about an hour (AUTH_METADATA_URL=none)"
    METADATA=""
fi
echo ""

# True when NAME is already registered in MCP_SCOPE with exactly this url and oauth.
registered_as() {
    python3 - "$1" "$2" "$MCP_SCOPE" "$PWD" <<'EOF'
import json, os, sys
name, want, scope, cwd = sys.argv[1], json.loads(sys.argv[2]), sys.argv[3], sys.argv[4]
try:
    if scope == "project":
        servers = json.load(open(".mcp.json")).get("mcpServers", {})
    else:
        cfg = json.load(open(os.path.expanduser("~/.claude.json")))
        servers = cfg.get("mcpServers", {}) if scope == "user" else \
            cfg.get("projects", {}).get(cwd, {}).get("mcpServers", {})
except (OSError, ValueError):
    sys.exit(1)
have = servers.get(name) or {}
same = have.get("url") == want["url"] and have.get("oauth") == want["oauth"]
sys.exit(0 if same else 1)
EOF
}

ONLY=" $* "
for entry in "${SERVERS[@]}"; do
    IFS='|' read -r NAME URL SCOPES <<< "$entry"
    [ $# -gt 0 ] && [[ "$ONLY" != *" $NAME "* ]] && continue
    JSON=$(printf '{"type":"http","url":"%s","oauth":{"clientId":"%s","callbackPort":%s,"scopes":"%s"%s}}' \
        "$URL" "$CLIENT_ID" "$CALLBACK_PORT" "$SCOPES" "$METADATA")
    if [ "${FORCE:-0}" != 1 ] && registered_as "$NAME" "$JSON"; then
        echo "$NAME: unchanged, sign-in kept"
        continue
    fi
    claude mcp remove "$NAME" -s "$MCP_SCOPE" > /dev/null 2>&1
    MCP_CLIENT_SECRET="$CLIENT_SECRET" claude mcp add-json --client-secret -s "$MCP_SCOPE" "$NAME" "$JSON"
done

# Workspace developer docs server: public, no OAuth
if [ $# -eq 0 ]; then
    claude mcp remove workspace-developer -s "$MCP_SCOPE" > /dev/null 2>&1
    claude mcp add --transport http -s "$MCP_SCOPE" workspace-developer https://workspace-developer.goog/mcp
fi

echo ""
echo "Next: sign in to each server, either inside Claude Code with /mcp,"
echo "or from the shell:"
echo ""
for entry in "${SERVERS[@]}"; do
    NAME=${entry%%|*}
    [ $# -gt 0 ] && [[ "$ONLY" != *" $NAME "* ]] && continue
    echo "  claude mcp login $NAME"
done
echo ""
echo "Then check with: claude mcp list"
