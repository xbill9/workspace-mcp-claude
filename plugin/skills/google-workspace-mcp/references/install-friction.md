# Installing Workspace MCP: where the friction is, and what can be automated

A review of Google's install and rollout of the Workspace remote MCP servers,
as seen from Claude Code. Sources: Google's
[Configure the Google Workspace MCP servers](https://developers.google.com/workspace/guides/configure-mcp-servers)
(last updated 2026-12-01), `gcloud` 594.0.1 help text, Google's OAuth metadata
and each server's protected-resource metadata, and Claude Code 2.1.337, all
read on 2026-12-06 unless a line says otherwise.

## What a user has to do

| # | Step | Where | Scriptable |
|---|---|---|---|
| 1 | Create or pick a Cloud project | console or gcloud | 🟢 yes |
| 2 | Turn on 9 APIs and 8 MCP services | console or gcloud | 🟢 yes |
| 3 | OAuth consent screen: branding, audience, scopes | console | ❌ no |
| 4 | OAuth client: Web application, redirect URI, **AI-powered agent** box | console | ❌ no |
| 5 | Copy the client ID and secret into the MCP client | console, then a file | ⚠️ half |
| 6 | Chat app page (only for sending Chat messages) | console | ❌ no |
| 7 | Register nine servers with the MCP client | MCP client | 🟢 yes |
| 8 | Sign in to each of the nine, one consent page each | browser | ❌ no (the clicks) |
| 9 | Make sign-ins renew (refresh tokens) | MCP client | 🟢 yes, with a workaround |

Google's **Quick setup for personal use** (new by GA) folds 1–4 into one
console page:
`https://console.cloud.google.com/auth/overview/personal?apis=ws,wsmcp,tasksmcp&clientType=web&isAgent=true`.
It creates the project, turns on "core Google Workspace APIs and MCP services",
and creates an agent client with no consent-screen setup, for the signed-in
account only. Its redirect-URI examples are Antigravity and claude.ai; Claude
Code's `http://localhost:8765/callback` has to be added by hand. Not run here:
which APIs "core" covers, and whether the client accepts the localhost URI.

## Where the friction comes from

**1. Every user must create an OAuth client by hand.** Google's authorization
server publishes no `registration_endpoint` and no
`client_id_metadata_document_supported` (from
`accounts.google.com/.well-known/openid-configuration`), so an MCP client
cannot register itself the way the MCP authorization spec allows. Claude
Code's own message for Google-hosted servers configured without a client is
"Incompatible auth server: does not support dynamic client registration"
(seen this session for two Google Cloud MCP servers). The one step every user
must do is the step nothing can script.

**2. There is no command for that client.** `gcloud iap oauth-brands` and
`gcloud iap oauth-clients` are deprecated, and their help says the API shut down
on 2026-03-19. `gcloud iam oauth-clients create` exists but accepts only the
`cloud-platform`, `openid`, `email` and `groups` scopes (workforce identity
clients), so it cannot make a client for Workspace scopes. Steps 3, 4 and 6
are console-only.

**3. Nine servers, nine sign-ins, one grant.** Each product is its own URL
(People on `people.googleapis.com`, the rest on `<product>mcp.googleapis.com`),
so an MCP client runs nine OAuth flows and stores nine tokens. All nine use one
OAuth client, so Google holds one grant: revoking any one token revokes all of
them. A client that revokes a server's old token on re-sign-in (Claude Code
does) turns "sign in Drive again" into "sign in everything again"
(`known-issues.md` §2).

**4. Sign-ins expire hourly by default.** The guide: Web application clients
"default to online access", and a refresh token needs `access_type=offline` or
the `offline_access` scope. An MCP client that follows the spec reads the
authorization server's metadata and sends neither. The workaround here is a
copy of Google's metadata whose `authorization_endpoint` carries
`access_type=offline&prompt=consent` (`known-issues.md` §1). On 2026-12-06
Google's authorization endpoint accepted `offline_access` alongside
`gmail.readonly` (it answered `invalid_scope` on 2026-10-06). Whether a sign-in
with it returns a refresh token has not been measured.

**5. Two scope lists that disagree.** The guide lists 27 distinct scopes across
the nine servers; the servers' protected-resource metadata (`scopes_supported`)
lists 56. The consent screen's Data Access step asks for the guide's list, yet
on 2026-11-29 an Internal consent screen granted all 56, including scopes it
did not list. A user who skips or mistypes that step sees no difference.

**6. Two services per product.** Each product needs its API and its MCP service
(People needs only its API), 17 in all. The guide's own enable-API link lists 8
APIs and leaves out `tasks.googleapis.com`, which this setup enables; whether
the Tasks MCP server works without it was not tested.

**7. Opaque failures.** A client without the AI-powered agent box gets "a generic
invalid token error" (the guide's known issues). A revoked token still shows
`✔ Connected` in `claude mcp list`, because most of these servers answer
`tools/list` without a token; the tools simply stop working.

**8. A moving target.** GA on 2026-11-24 added the agent-client rule and form
elicitation for new tools; 2027-02-01 makes elicitation required for the older
tools (hosts without it use `/mcp/v1self`) and brings the AI Tools Addendum;
2027-04-01 enforces Standard Tier limits and starts Scaled Tier billing
(`general-availability.md`). The guide changed again on 2026-12-01.

## What this repository automates, and what stays manual

| Step | Here | Why |
|---|---|---|
| APIs and MCP services | 🟢 `bootstrap.sh` (gcloud) | public API |
| Client ID and secret | 🟢 `bootstrap.sh` reads the downloaded JSON | the file is the only copy; the secret never enters the transcript |
| Registration | 🟢 `claude_setup.sh`, keeps unchanged servers and their sign-ins | `claude mcp add-json --client-secret` |
| Refresh tokens | 🟢 `authServerMetadataUrl` points at `plugin/oauth/google-offline.json` on GitHub by default | Claude Code keeps the query string of `authorization_endpoint` |
| Which servers need a sign-in | 🟢 `mcp_status.sh --need-login` | asks Google's tokeninfo per token |
| Sign-in | ⚠️ `bootstrap.sh` opens each one that needs it, in turn | the Allow click is a grant of the user's data |
| Consent screen, client, agent box | ❌ console (Quick setup) | no API (above) |
| Chat app | ❌ console | no gcloud command group |
| Reading the secret off the page | ❌ the user downloads it | Claude Code's auto mode refuses, and it would land in the transcript |

The whole path: Quick setup in the console, add the localhost redirect URI,
download the JSON, `make setup`.

Checking, tracking and auditing scopes against an org policy: `scopes.md`.

## What would remove the manual steps

- Client ID metadata documents or dynamic client registration on
  `accounts.google.com`: no console client at all.
- One sign-in for all Workspace servers, or one grant per server: no revoke
  cascade, one consent page.
- Offline access by default for clients marked as AI-powered agents: no
  metadata workaround.
- One scope list, published in both the guide and `scopes_supported`.
