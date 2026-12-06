# Workspace MCP

This workspace provides a set of scripts to initialize a Google Cloud project and connect **Claude Code** (and Gemini CLI) to the Google Workspace remote Model Context Protocol (MCP) servers.

Google Workspace MCP is generally available since 2026-11-24 for Gmail, Drive, Docs, Sheets, Slides, Calendar, Chat and Tasks; People stays in preview. GA requires the OAuth client to be marked **Use this client for an AI-powered agent**, and brings form elicitation (confirmation prompts) and usage tiers. What changed and where this setup stands: [`general-availability.md`](plugin/skills/google-workspace-mcp/references/general-availability.md).

## Install as a Claude Code plugin

The setup is packaged as the `google-workspace-mcp` skill, so Claude Code can walk through it, check what is already done, sign in and test:

```
/plugin marketplace add xbill9/workspace-mcp-claude
/plugin install google-workspace-mcp@workspace-mcp-claude
```

Then ask Claude Code something like *"connect my Gmail and Drive to Claude Code"*. The skill lives in `plugin/skills/google-workspace-mcp/`: `SKILL.md`, the scripts in `scripts/`, and `references/` for the console steps, scopes and tools. The scripts at the repo root are wrappers around the skill's copies, so `./bootstrap.sh` and the rest work from a clone too.

## Known issues: sign-in

Two limits, measured on 2026-10-04 and 2026-10-06 with Claude Code 2.1.289 and 2.1.291 and one OAuth client shared by all eight servers. Details and evidence: [`known-issues.md`](plugin/skills/google-workspace-mcp/references/known-issues.md). Every other quirk seen during setup (sign-in pages, servers, Claude Code, Cloud console, environment) is catalogued in [`quirks.md`](plugin/skills/google-workspace-mcp/references/quirks.md).

- 🟢 **Sign-ins renew on their own.** Claude Code's authorization request has no `access_type=offline`, so by default Google issues no refresh token and a sign-in lasts about an hour. [`plugin/oauth/google-offline.json`](plugin/oauth/google-offline.json) is Google's OAuth metadata with `access_type=offline&prompt=consent` in its authorization endpoint, and `claude_setup.sh` points each server's `authServerMetadataUrl` at its GitHub raw URL. Claude Code fetches it at every renewal. `oauth_metadata.sh` publishes your own copy to Cloud Storage instead, if you would rather not depend on GitHub.
- ⚠️ **Signing a working server in again revokes every server's token.** Claude Code revokes the server's old token, and Google revokes the whole grant for the OAuth client the nine servers share. Revoking a single Drive token took Gmail with it; a sign-in on its own revokes nothing. `claude mcp list` keeps showing `✔ Connected`, and in a session the revoked servers' tools are simply missing.

To work with them:

- 🟢 `make setup` (`bootstrap.sh`) signs in only the servers that need it (`./mcp_status.sh --need-login`), so a re-run never revokes a working sign-in. Then `./mcp_test.sh`.
- 🟢 A server whose token is `revoked` or `expired` can be signed in on its own. Never sign in again a server whose token still works.
- Before a working session, `./mcp_status.sh --verify` reports each token as `valid`, `expired` or `revoked`.

## Servers

| Server | URL | Tools |
|---|---|---|
| gmail | `https://gmailmcp.googleapis.com/mcp/v1` | 30 |
| drive | `https://drivemcp.googleapis.com/mcp/v1` | 15 |
| docs | `https://docsmcp.googleapis.com/mcp/v1` | 2 |
| sheets | `https://sheetsmcp.googleapis.com/mcp/v1` | 9 |
| slides | `https://slidesmcp.googleapis.com/mcp/v1` | 4 |
| calendar | `https://calendarmcp.googleapis.com/mcp/v1` | 9 |
| chat | `https://chatmcp.googleapis.com/mcp/v1` | 9 |
| people | `https://people.googleapis.com/mcp/v1` | 3 |
| tasks | `https://tasksmcp.googleapis.com/mcp/v1` | 9 |
| workspace-developer | `https://workspace-developer.goog/mcp` | docs search, no OAuth |

Tool counts are from the servers' `tools/list` on 2026-11-24. All servers use Streamable HTTP and OAuth 2.0.

### MCP protocol version

The MCP 2026-07-28 specification makes the protocol stateless: a `server/discover` request replaces the `initialize` handshake. `./mcp_probe.sh` checks each server:

- gmail, drive, docs, sheets, slides, calendar and chat advertise `2026-07-28` alongside 2024-11-05 through 2025-11-25.
- people does not answer `server/discover`, so it is on the 2025-11-25 handshake only.
- All eight negotiate `2025-11-25` over `initialize`, so any current client connects.
- Tasks (GA, 2026-11-24) advertises `2026-07-28` as well: 8 of 9 servers, 69 tools, by `./mcp_probe.sh` on 2026-11-24.

## Scripts

### `init.sh`
Initializes the Google Cloud environment.
- Sets the project ID.
- Enables the Gmail, Drive, Docs, Sheets, Slides, Calendar, Chat, People and Tasks APIs.
- Enables the matching MCP services (`gmailmcp`, `drivemcp`, `docsmcp`, `sheetsmcp`, `slidesmcp`, `calendarmcp`, `chatmcp`; People serves MCP from `people.googleapis.com`).
- Creates a `.env` file with default configurations.
- Configures Application Default Credentials (ADC).

### `set_env.sh`
Refreshes the `.env` file from the current `gcloud` project and checks authentication.

### `set_adc.sh`
Ensures that both `gcloud` and ADC are authenticated. Source it: `source ./set_adc.sh`.

### `save_oauth.sh`
Prompts for the project ID, OAuth client ID and client secret, keeps them in your home directory, and exports `PROJECT_ID`, `CLIENT_ID` and `CLIENT_SECRET`. Source it: `source ./save_oauth.sh`.

### `claude_setup.sh`
Registers all nine Workspace servers plus `workspace-developer` with Claude Code, using `claude mcp add-json --client-secret`. Each server gets every scope it advertises pinned in `oauth.scopes`, and all share one OAuth callback port. Claude Code stores the client secret in its credential store, never in a config file. A server already registered exactly as the script would write it is left alone, with its sign-in; `./claude_setup.sh gmail` limits a run to named servers, and `FORCE=1` re-registers unchanged ones (after a new client secret).

| Variable | Default | Meaning |
|---|---|---|
| `CALLBACK_PORT` | `8765` | Port in the redirect URI `http://localhost:PORT/callback` |
| `MCP_SCOPE` | `user` | `user` (all projects), `local` (this project, private), or `project` (writes `.mcp.json`, no secret) |
| `AUTH_METADATA_URL` | `~/oauth_metadata_url.txt`, else this repo's `plugin/oauth/google-offline.json` on GitHub | OAuth metadata URL set as each server's `authServerMetadataUrl`; `none` means no refresh tokens |

### `oauth_metadata.sh`
Publishes Google's OAuth metadata, with `access_type=offline&prompt=consent` added to its authorization endpoint, as a public object at `https://storage.googleapis.com/<project>-oauth-metadata/google-offline.json`, checks that it is readable, and writes the URL to `~/oauth_metadata_url.txt`. The project comes from `GOOGLE_CLOUD_PROJECT`, else `~/project_id.txt`. The object holds nothing secret. Optional: without it, `claude_setup.sh` uses the copy in this repository.

### `mcp_probe.sh`
Reports, without credentials, each server's advertised MCP versions, negotiated legacy version, tool list and OAuth resource scopes.

### `mcp_status.sh`
Shows, per server, whether it is registered for this directory, whether Claude Code holds a token, and the minutes until it expires. `--verify` also asks Google whether each token is still accepted and reports revoked ones. `--need-login` prints only the servers that need signing in (no token, revoked, or expired without a refresh token). Token values are never printed.

### `mcp_scopes.sh`
Scopes per server: pinned (`claude_setup.sh`), advertised (each server's `scopes_supported`) and granted (Google's tokeninfo). `show`, `diff [--services]` (new scopes and new Workspace MCP services), `baseline`, `audit POLICY` and `pin POLICY [--write]` against an org policy file of `allow`/`deny`/`review` rules. Each organization sets its own policy: the 56 scopes `claude_setup.sh` pins and the examples in `plugin/skills/google-workspace-mcp/policies/` are starting points, not recommendations, and narrowing belongs before the first sign-in. Enforcement is in the Admin console; details in [`scopes.md`](plugin/skills/google-workspace-mcp/references/scopes.md).

### `mcp_login.sh`
Signs in without an interactive terminal (for example from Claude Code's Bash tool): `./mcp_login.sh start gmail` prints the Google sign-in URL and waits on `localhost:8765`; after Allow in the browser, `./mcp_login.sh check gmail` confirms. `start` drops the server's existing sign-in.

### `mcp_test.sh`
Read-only end-to-end test. Runs one headless Claude Code session allowed only read tools (Gmail labels, recent Drive files, one Doc, Sheet and Slides deck found by search, calendar list, Chat conversations, your profile) and grades each server from the tool results:

```
server    result            ok  err  tools
gmail     PASS               1    0  list_labels
...
8 of 8 servers passed.
```

`./mcp_test.sh slides` tests one server. Exit status is 0 only when every server passes.

### `mcp_setup.sh`
Prints the authentication commands for Claude Code and Gemini CLI.

## Quick start

1. **Console, once:** open Google's [Quick setup for personal use](https://console.cloud.google.com/auth/overview/personal?apis=ws,wsmcp,tasksmcp&clientType=web&isAgent=true). It creates or picks the project, turns on the APIs and MCP services, and creates an OAuth client marked **Use this client for an AI-powered agent**. Add the redirect URI `http://localhost:8765/callback` and download the client JSON. For sending Chat messages, also configure the Chat app ([`console-setup.md`](plugin/skills/google-workspace-mcp/references/console-setup.md) §5).
2. **`make setup`** (`./bootstrap.sh [path/to/client.json]`; default: the newest `~/Downloads/client_secret_*.json`). It turns on anything still off, installs the client (to `~/client_id.txt` and `~/client_secret.txt`, mode 600, never printed), registers the servers, and opens a sign-in for each server that needs one.
3. **`make status`** and `make test`, then try *"When is my next meeting?"*.

`make setup` is safe to re-run: unchanged servers keep their sign-ins and only servers without a working token are signed in. `--no-apis` skips the gcloud step; `--no-login` skips sign-in.

What can and cannot be scripted, and why: [`install-friction.md`](plugin/skills/google-workspace-mcp/references/install-friction.md).

Most servers show `✔ Connected` before sign-in because they answer `tools/list` without a token. Tool calls still need the sign-in.

## Getting Started with Claude Code: manual or multi-user setup

For an OAuth client several people sign in with, or to choose scopes yourself:

1. Run `./init.sh` and follow the prompts to set your Project ID.
2. Configure the Chat app (required to send Chat messages): Google Cloud console → **Google Chat API → Manage → Configuration**. App name `Chat MCP`, avatar `https://developers.google.com/chat/images/quickstart-app-avatar.png`, description `Chat MCP server`, interactive features off, **Log errors to Logging**, Save.
3. Configure the OAuth consent screen: **Google Auth Platform → Branding → Get Started**, Audience **Internal** (or External plus yourself as a test user), then add the scopes below under **Data Access**.
4. Create the OAuth client: **Google Auth Platform → Clients → Create Client**, type **Web application**, tick **Use this client for an AI-powered agent**, and add these Authorized redirect URIs:
   - `http://localhost:8765/callback` (Claude Code, matches `CALLBACK_PORT`)
   - `https://claude.ai/api/mcp/auth_callback` (only if you also add the servers as claude.ai / Claude Desktop custom connectors)
   - `https://antigravity.google/oauth-callback` (only if you also use Antigravity CLI)
5. Download the client JSON, then `make setup`.

### OAuth scopes

| Server | Scopes (`https://www.googleapis.com/auth/…`, except `https://mail.google.com/`) |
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

These are every scope each server advertises (`scopes_supported` in its protected-resource metadata), 56 distinct, which include all of Google's guide; `https://mail.google.com/` and `gmail.messages.delete` allow permanent deletion. `gmail.modify` and `calendar.events` are write scopes: with them Gmail's trash, spam and label tools and Calendar's create, update and delete tools work, and Google asks for confirmation before high-impact calls. A tool that still fails with `insufficient_scope` needs its scope added to `SERVERS` in `claude_setup.sh` and the consent screen, the script re-run, and that server signed in again.

### claude.ai and Claude Desktop

Claude.ai and Claude Desktop (Pro, Max, Team or Enterprise) use custom connectors instead: **Settings → Connectors → Add custom connector**, one per server URL above, with the OAuth client ID and secret under **Advanced settings**. That client needs the `https://claude.ai/api/mcp/auth_callback` redirect URI.

## Getting Started with Gemini CLI

1. Steps 1–3 above.
2. `source ./save_oauth.sh` so `${CLIENT_ID}` and `${CLIENT_SECRET}` in `.gemini/settings.json` resolve.
3. Start Gemini CLI and run `./mcp_setup.sh` for the `/mcp auth` commands.

## Other MCP clients: Codex CLI and Antigravity CLI

The servers work from other MCP clients too, with differences that matter: where each client keeps the client secret, which redirect URI it uses, which scopes it requests and whether it asks Google for a refresh token. Antigravity CLI sends `access_type=offline` and keeps a refresh token, so its sign-ins renew, but it requests every scope a server lists (for Gmail, full mailbox access including permanent delete) and stores the refresh token and client secret in a mode-644 file. Codex CLI's request matches Claude Code's, and its sign-ins also last an hour. Every client configured with the same OAuth client shares one Google grant: revoking one Codex token signed Antigravity out too. Details and setup in [`plugin/skills/google-workspace-mcp/references/clients.md`](plugin/skills/google-workspace-mcp/references/clients.md).

## Security

These servers can read, change and delete Workspace data as you. Content in emails and documents can carry hidden instructions (indirect prompt injection), so review the actions your client takes and avoid pointing it at untrusted content.

## References

- [Configure the Google Workspace MCP servers](https://developers.google.com/workspace/guides/configure-mcp-servers)
- [MCP Configuration for Google Workspace with Antigravity CLI](https://dev.to/gde/mcp-configuration-for-google-workspace-with-antigravity-cli-3f34)
- [Claude Code MCP documentation](https://code.claude.com/docs/en/mcp)
- [The 2026-07-28 MCP specification](https://blog.modelcontextprotocol.io/posts/2026-07-28/)
- [Google Cloud MCP known issues](https://docs.cloud.google.com/mcp/known-issues)
