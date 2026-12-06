# Workspace MCP install: Google's claims against a measured Claude Code install

#### The lede

Google built the Workspace MCP servers for one developer with one account. The
one-page setup Google points to creates a client that "works only for your
Google Account". Everything an organization needs beyond that is manual or
missing:
- an OAuth client that no API can create;
- scope lists typed by hand into two consoles;
- a client secret on every user's machine;
- nine sign-ins per person;
- one 5,000-requests-a-day ceiling per product, shared by everyone on the project;
- an Admin console whose agent list leaves these clients out.

| Claim in the lede | Evidence | Source |
|---|---|---|
| The one-page setup is for one account | Quick setup creates "an OAuth 2.0 client that works only for your Google Account"; "If multiple users will sign in with your OAuth client", the Guide sends you to the full manual path | Guide |
| No API can create the OAuth client | `gcloud iap oauth-clients`: deprecated, shut down 2026-03-19 per its help; `gcloud iam oauth-clients` accepts only `cloud-platform`, `openid`, `email`, `groups`; Google's authorization server offers no client registration | gcloud 594.0.1; `accounts.google.com/.well-known/openid-configuration` |
| Scopes typed by hand into two consoles | Consent screen: "Manually add scopes" (Guide). Admin console, per client: "Specific Google data" pre-fills only Google Sign-in; the rest go in via "Add more OAuth scopes" | Guide; Admin console, 2026-12-06 |
| A client secret on every user's machine | Claude Code registers each server with `claude mcp add-json --client-secret`, per user, per machine | `claude_setup.sh` |
| Nine sign-ins per person | One OAuth flow per server, each with a consent page; revoking one token revoked all nine | measured 2026-10-04 to 2026-12-06 (`known-issues.md`) |
| One ceiling per product, per project | "capped at 5,000 requests per day, per project, per product. Submitting quota increase requests isn't possible on the Standard Tier." Scaled Tier bills MCP "from the first request starting April 1, 2027" | Google release notes, 2026-11-24 |
| The Admin console leaves these clients out | Agent access controls list 9 Agent Platform agents and not the AI-agent-flagged Claude Code client; its OAuth log events show "By an agent" = False | Admin console, 2026-12-06 |

#### What grows with each user, and what grows with each organization

| | Once per organization | Once per user | Scriptable |
|---|---|---|---|
| Project, APIs, MCP services | ✔ | | 🟢 gcloud |
| Consent screen and scope list | ✔ | | ❌ console |
| OAuth client with the AI-agent box | ✔ | | ❌ console |
| Chat app (to send messages) | ✔ | | ❌ console |
| Scope policy, and enforcing it per client | ✔ | | ❌ Admin console, by hand |
| Client ID and secret on the machine | | ✔ | ⚠️ from a file someone hands out |
| Register nine servers | | ✔ | 🟢 `claude_setup.sh` |
| Nine consent pages | | ✔ | ❌ each Allow is the user's |
| Offline-access workaround | | ✔ | 🟢 hosted metadata URL |
| Re-sign-in after any revoke: all nine | | ✔ | ⚠️ `bootstrap.sh` finds which |
| Standard Tier quota | shared by every user of the project | | ❌ fixed; Scaled Tier is billed |

Not measured here: claude.ai organization connectors (which may change the
per-user secret step), and a rollout to more than one user.

#### Method

Google's GA announcement (2026-11-24) describes the Workspace MCP servers as
simple to connect. This page sets each claim beside what installing them in
Claude Code took, measured in this repository between 2026-10-04 and
2026-12-06 (Claude Code 2.1.289 to 2.1.337), and says who can close each gap:
Google, Anthropic (Claude Code), or client-side tooling.

Sources for Google's wording:
[Workspace Updates, 2026-11-24](https://workspaceupdates.googleblog.com/2026/11/mcp-servers-cli-standardized-usage-tiers-now-available.html) (WU),
[Workspace blog, 2026-11-24](https://workspace.google.com/blog/product-announcements/built-for-trust-and-control-new-ai-agent-protections-and-developer-tools-in-google-workspace?hl=en) (WB),
[Configure the Google Workspace MCP servers](https://developers.google.com/workspace/guides/configure-mcp-servers), last updated 2026-12-01 (Guide).

## What Google gets right

- 🟢 **Hosted servers, no code.** Nine Streamable HTTP endpoints; nothing to
  run. All nine passed `mcp_test.sh` once signed in.
- 🟢 **Quick setup for personal use.** One console page creates the project,
  turns on the APIs and MCP services and makes an agent OAuth client, with no
  consent-screen setup (Guide).
- 🟢 **Confirmation prompts on the server.** Sensitive actions ask through MCP
  form elicitation, which Claude Code supports (`general-availability.md`).
- 🟢 **Refresh tokens work** once the client asks for offline access: all nine
  servers renewed without a browser after the metadata workaround (2026-11-29).

## The gaps

| # | Google says | Measured in Claude Code | Who can close it |
|---|---|---|---|
| 1 | "configure a project, enable the APIs and MCP services, and create an OAuth client on a single page" (Guide) | The page is one step of several: add Claude Code's redirect URI by hand (the page's examples are Antigravity's and claude.ai's), download the secret, configure the Chat app on a second page to send Chat messages, register nine servers, sign in nine times. The Guide mentions "Claude Code" 0 times. | Google (docs, redirect presets) |
| 2 | "without custom integration code", "pre-built tools out of the box" (WU) | True for the servers. Each client still registers nine servers with a client ID and secret; the Guide's own Claude and Antigravity steps end "Repeat these steps for each Google Workspace server". | Google (one endpoint or a bundle); clients (import a set) |
| 3 | "Since Google fully manages these tools" (WU) | The user manages the OAuth client: Google's authorization server publishes no `registration_endpoint` and no client ID metadata document support, so no MCP client can register itself. Claude Code's message for Google-hosted servers without a client: "Incompatible auth server: does not support dynamic client registration". | Google |
| 4 | (implied by 1–3: scriptable setup) | No API for the client. `gcloud iap oauth-clients` is deprecated and, per its help, shut down 2026-03-19; `gcloud iam oauth-clients` accepts only `cloud-platform`, `openid`, `email`, `groups`. gcloud has no Chat command group. Consent screen, client, agent checkbox and Chat app are console-only. | Google |
| 5 | "scoped sign-in" (WU, WB) | Nine sign-ins, one grant. All nine servers share one OAuth client, and revoking any one token revoked them all (measured: revoking Drive took Gmail). A client that revokes the old token on re-sign-in turns one re-auth into nine. | Google (grant model); Anthropic (revoke on re-sign-in) |
| 6 | "streamlined way to connect" (WB) | Sign-ins expired hourly by default. The Guide's own troubleshooting says Web clients "default to online access" and need `access_type=offline` or `offline_access`. A spec-following MCP client sends neither: Google's metadata advertises `openid`, `email`, `profile` only. Fixed here by serving a copy of Google's metadata with `access_type=offline&prompt=consent`. Google's endpoint accepted `offline_access` on 2026-12-06 (refresh issuance not measured). | Google (offline by default for agent clients); Anthropic (an offline option for user config) |
| 7 | "least-privilege scopes" (WB) | Three scope lists: Guide 27, servers' `scopes_supported` 56, consent screen whatever was pasted. An Internal consent screen granted all 56 while listing 27 (2026-11-29). Quick setup has no scope list. Nothing announces new scopes; `mcp_scopes.py diff` exists because of that. | Google |
| 8 | (GA rollout) | Two enables per product (17 services). The Guide's enable-API link omits `tasks.googleapis.com`. gcloud also offers `classroommcp` and `workspacemcp` services that the Guide does not set up. The Guide changed between 2026-11-24 and 2026-12-01. | Google |
| 9 | (errors) | A client without the agent checkbox gets "a generic invalid token error" (Guide). Revoked servers still show `✔ Connected` in `claude mcp list`, because most answer `tools/list` without a token. | Google (error text); Anthropic (status) |
| 10 | "admins to manage agent access in the admin console just like traditional apps" (WU) | Observed 2026-12-06 (below): the console's **Agent access controls** list shows 9 agents, all Agent Platform agents; the AI-agent-flagged Claude Code client is absent, and the page sends "all other connections" to App access control, where it is one of 108 apps with nothing marking it as an agent. Its OAuth log events record "By an agent" = False. The confirmation rules ("User review for external agents") exist and are set per org unit. | Google |

## Effort, counted

| | Google's description | Claude Code, measured |
|---|---|---|
| Console pages | 1 | 1–2 (Quick setup; Chat app for sending messages), or 4 without Quick setup |
| Values typed by hand | client name, redirect URI | client name, redirect URI, plus moving the secret file |
| Server registrations | — | 9 |
| Browser consent pages | — | 9, each a full consent page |
| Re-sign-ins without offline access | — | 9 an hour |
| Steps no script can do | — | consent screen, client, agent checkbox, Chat app, secret download, each Allow |

## Where the gap is Claude Code's

- No user-config way to add `access_type=offline` or `offline_access` without
  pinning it in scopes; Claude Code 2.1.337 has `appendOfflineAccess`,
  `authorizationUrl` and `tokenUrl`, and `claude mcp add-json` dropped the
  latter two from a user server (2026-12-06).
- Revoking a server's old token on re-sign-in, which Google applies to the
  whole shared grant.
- `✔ Connected` for servers whose token was revoked.

## What Google will say, and the answer

- **"Use Quick setup."** It covers one of the ten gaps (consent-screen setup)
  and parts of 1 and 4, for one personal account. Multi-user setups still go
  through the full console path.
- **"Hourly sign-in is the client's job."** The Guide documents the fix, but
  Google's metadata does not advertise `offline_access`, so a client that
  follows the MCP spec has no signal to send it.
- **"Use the Workspace CLI."** A different product with its own sign-in; not
  measured here.
- **"Admins have controls."** Some exist (confirmation rules, per-client
  access with a scope list); the agent inventory and the audit log's agent
  columns do not cover an MCP client's OAuth client (below). Developers
  installing for themselves still face 1–9.

## The admin side, observed 2026-12-06

Read in the Google Admin console of the `glitnir.com` organization as a super
admin; nothing was changed.

| Where | What is there | Claude Code's client |
|---|---|---|
| AI and agents → Agent access controls → Manage agents | 9 active agents, all "Personal agent" with `spiffe://agents.global.org-…/aiplatform/…` IDs (Cloud Operator, Personal Agents); the Type filter offers only "Studio flow". The page: "To manage Workspace data access for all other connections, go to App access control." | ❌ not listed, although its OAuth client has **Use this client for an AI-powered agent** ticked |
| AI and agents → Settings → External agent access | One setting: **Agent attribution** (BETA): attribute to agent or user by context (selected), always to the user, or always to the agent. No allow or block switch. | applies to "external agents"; which clients count was not shown |
| AI and agents → Settings → User review for external agents | External collaboration, Internal collaboration, External data access: "Require user approval, Except when user always allows", ON. Internal data access: Allow. Settable per org unit or group. | these are the server-side confirmation prompts (form elicitation) |
| Security → API controls → App access control | 108 accessed apps. Four OAuth clients of the setup project are listed separately under the same name, "Workspace MCP Servers", Web, Internal, distinguished only by client ID; Claude Code's is on page 2: "Gmail, Calendar, +6", access "Not configured". Access choices per client and org unit: Trusted, Limited, Specific Google data (a scope list, with "Add more OAuth scopes"), Blocked. | ⚠️ listed like any web app; nothing marks it as an agent. "Specific Google data" is the place an org could enforce a scope policy (not saved, so not tested) |
| Reporting → Audit and investigation → OAuth log events | New columns: **By an agent**, **Agent ID**, **User approved**. | ❌ its 9 grants (15:12–15:14) and 39 revokes logged "By an agent" = False, Agent ID and User approved empty |

Not checked: the Gmail, Drive and Calendar audit logs for MCP tool calls, where
agent actions and user confirmations may be recorded.

The same log shows when the sign-ins were lost: 39 Revoke events at
2026-12-06T14:57:31-05:00, all in one second, from the user's own IP address,
across three OAuth clients of the setup project (one carrying `cloud-platform`).
Claude Code revoking a server's token touches only its own client; removing the
app ("Workspace MCP Servers") from the Google Account's third-party connections
would remove every client of the project at once. The log does not say which
happened.

## What would close most of it

1. Client ID metadata documents or dynamic client registration on
   `accounts.google.com` (gaps 3, 4).
2. Offline access by default for clients marked as AI-powered agents, or
   `offline_access` in the advertised scopes (6).
3. One grant per server, or one endpoint for all of Workspace (2, 5).
4. One published scope list that matches `scopes_supported`, with a changelog (7).
5. A Claude Code section in the Guide, with the localhost redirect preset (1).
6. Agent-flagged OAuth clients in the Admin console's agent list and the
   audit log's agent columns (10).

Evidence: `plugin/skills/google-workspace-mcp/references/install-friction.md`,
`known-issues.md`, `scopes.md`, `general-availability.md`, and
`docs/article/evidence/`.
