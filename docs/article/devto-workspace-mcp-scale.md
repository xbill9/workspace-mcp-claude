---
title: "Workspace MCP at General Availability: Deploying and Configuring It With Claude Code"
published: false
description: "At general availability every Workspace MCP client must be marked as an AI-powered agent. OAuth drives the rest of a deployment too: a console client, a secret per machine, nine consents per user, and scopes typed into three places."
tags: claudecode, mcp, googleworkspace, oauth
cover_image: https://raw.githubusercontent.com/xbill9/workspace-mcp-claude/main/docs/article/devto-cover-scale.68564a65.jpg
---

The Google Workspace remote MCP servers and the Google Workspace CLI are generally available. This article provides a step by step guide to deploying and configuring the MCP servers with Claude Code for an organization. OAuth drives most of it: the client, its consent screen, its scopes and its tokens decide what an administrator builds, what every user repeats, and what stays manual.

https://github.com/xbill9/workspace-mcp-claude

---

#### The Short Version

Google hosts the nine servers. At general availability it rejects requests from an OAuth client without the Use this client for an AI-powered agent setting, and its authorization server offers no client registration, so every deployment starts from a client an administrator sets up in the Google Cloud console.

The rest is mostly OAuth too: a client ID and secret on every user's machine, nine consent pages per user that share one grant, offline access requested so sign-ins outlast an hour, and one scope decision typed into the consent screen, the Admin console and the client configuration. A revoke on that grant covers every OAuth client in the project, as Google's OAuth documentation describes, so it also signed out the Workspace CLI on the same machine.

Google's guide offers two paths: Quick setup, which creates a client that "works only for your Google Account", and a multi-user path through the console, which this article follows. Outside OAuth, an organization adds a Chat app page, shares one daily request ceiling per product across everyone on the project, and finds these clients missing from the Admin console's agent list.

---

#### Didn't You Already Cover the Setup?

The earlier articles in this series set up the nine servers for one account and kept their sign-ins alive with refresh tokens. This one asks the next question: what happens when a second, tenth or hundredth person needs the same thing, and an administrator needs to control and audit it.

---

#### What Does Google Say?

Google's general availability posts of November 24, 2026 describe the servers as simple for developers to connect, usable without custom integration code, fully managed by Google, and secured with scoped sign-in and least-privilege scopes. They say administrators can manage agent access in the Admin console like any other app, set confirmation rules, and read agent actions in audit logs, with more granular agent policies still to come.

The posts describe hosts only as AI agents and third-party AI tools, and name no client. Google's configuration guide, last updated December 1, 2026, has sections for Antigravity and for Claude.ai and Claude Desktop, and no section for Claude Code.

The guide sets three rules that shape everything below. User-delegated clients that call the servers "must have Use this client for an AI-powered agent selected". The `/mcp/v1` endpoint asks the user for approvals through MCP form elicitation, and `/mcp/v1self` serves hosts without it. Google's OAuth 2.0 server "doesn't expose an RFC 7591 Dynamic Client Registration endpoint".

The Workspace CLI, `gwscli`, became generally available with the servers. Its guide, updated December 9, 2026, names Claude Code among the agents it connects.

---

#### At This Point You Should Have…

- A Google Workspace organization and an administrator account for it.
- A Google Cloud project with the Workspace APIs and MCP services enabled.
- Claude Code with the nine servers registered and signed in, as in the earlier articles.
- This repository cloned, for `mcp_scopes.sh`, `mcp_status.sh` and `bootstrap.sh`.

---

#### Step 1 — Count What Grows With Each User

Every deployment step is paid either once per organization or once per user. The per-user steps are the ones that multiply. Six of the ten rows below are OAuth: the consent screen, the client, the scope policy, the client secret, the consent pages and the re-sign-in after a revoke.

| Step | Per organization | Per user | Scriptable |
|---|---|---|---|
| Project, APIs, MCP services | ✔ | | 🟢 gcloud |
| Consent screen and scope list | ✔ | | ❌ console |
| OAuth client with the AI-agent setting | ✔ | | ❌ console |
| Chat app, for sending messages | ✔ | | ❌ console |
| Scope policy, enforced per client | ✔ | | ❌ Admin console |
| Client ID and secret on the machine | | ✔ | ⚠️ from a file someone hands out |
| Register nine servers | | ✔ | 🟢 `claude_setup.sh` |
| Nine consent pages | | ✔ | ❌ each Allow is the user's |
| Re-sign-in after a revoke: all nine | | ✔ | ⚠️ `bootstrap.sh` finds which |
| Standard Tier quota | shared by the project | | ❌ fixed |

---

#### Step 2 — Try to Script the OAuth Client

An organization creates one OAuth client and marks it for an AI-powered agent. Google's guide does it in the console. The command line offers two candidates, and neither creates a Workspace client:

```
$ gcloud iap oauth-clients create --help
(DEPRECATED) This command is deprecated and will be non-functional after
the IAP OAuth Admin APIs are turned down. ... March 19, 2026: The IAP OAuth
Admin APIs will be permanently shut down.

$ gcloud iam oauth-clients create --help
--allowed-scopes=[ALLOWED_SCOPES,...]
   The following scopes are currently supported:
   ◆ https://www.googleapis.com/auth/cloud-platform
   ◆ openid
   ◆ email
   ◆ groups
```

The consent screen, the client, the AI-agent setting and the Chat app page are console steps for every organization. gcloud has no `chat` command group for the last one.

At general availability the AI-agent setting is a requirement. The guide's troubleshooting section lists a client without it as a cause of rejected requests and of `401` and `403` errors on tool calls.

---

#### Step 3 — Look for Client Registration

The MCP authorization specification lets a client register itself with the authorization server, which removes the console step. Google's authorization server publishes neither mechanism:

```
$ curl -s https://accounts.google.com/.well-known/openid-configuration
 "registration_endpoint": null,
 "client_id_metadata_document_supported": null,
 "scopes_supported": ["openid", "email", "profile"]
```

The general availability guide states the same: sign-in stalls for MCP clients that expect registration "unless you configure a static Google Cloud OAuth 2.0 client ID and client secret". Claude Code reports Google-hosted servers configured without a client as an incompatible auth server that does not support dynamic client registration. Every MCP client therefore ships with a client ID and secret someone created by hand.

---

#### Step 4 — Hand the Client to Each User

Claude Code keeps the client secret in its own credential store, one machine at a time:

```
MCP_CLIENT_SECRET="$CLIENT_SECRET" claude mcp add-json --client-secret -s user gmail "$JSON"
```

An organization distributes the same ID and secret to every user who installs the servers, nine registrations each. `bootstrap.sh` in the repository reads the downloaded client file and registers all nine, and leaves an unchanged server and its sign-in alone on a re-run.

---

#### Step 5 — Sign In Nine Times

Claude Code runs one OAuth flow per server, and each shows its own consent page, so a user clicks Allow nine times. All nine use one OAuth client, which gives Google one grant per user: revoking one server's token revoked every server's token. A user who signs one server in again while it still works loses all nine.

The revoke reached past the nine servers, which is how Google documents revocation: it "removes all OAuth 2.0 scopes previously granted to a project, invalidating any issued access or refresh tokens for all clients registered under that project." In the same second as the 36 revokes on the Claude Code client, the audit log recorded revokes on two other OAuth clients of the project, one of them the client the Workspace CLI uses on the same machine. The CLI's cached sign-in now fails:

```
$ gwscli tasks list_task_lists
Error: failed to obtain authorization token: oauth2: "invalid_grant" "Token has been expired or revoked."
```

`mcp_status.sh --need-login` lists only the servers without a working token, and `bootstrap.sh` signs in only those.

---

#### Step 6 — Keep the Sign-Ins Alive

Google's guide states that Web application clients default to online access, which ends a sign-in after about an hour, and that a client receives a refresh token by sending `access_type=offline` or asking for the `offline_access` scope. A client that follows the MCP specification takes its sign-in settings from Google's metadata, which lists `openid`, `email` and `profile` as its scopes and leaves out `offline_access`, so the client asks for neither.

The repository points every server at a copy of Google's metadata that asks for offline access. All nine hold refresh tokens:

```
$ ./mcp_status.sh --verify
server    registered  token    min left  refresh
gmail     yes         valid          17  yes
...
tasks     yes         valid          20  yes

9 of 9 servers hold a token Google accepts.
```

---

#### Step 7 — Decide the Scopes

There are three scope lists and they disagree. Google's guide lists 27 scopes for the nine servers. The servers themselves advertise 56 in their protected-resource metadata. The consent screen holds whatever an administrator pasted, and an Internal consent screen granted all 56 while listing 27.

Each token carries exactly the scopes its server asked for:

```
$ ./mcp_scopes.sh show --granted
gmail  (20 pinned, 20 advertised, 20 granted)
drive  (3 pinned, 3 advertised, 3 granted)
docs  (5 pinned, 5 advertised, 5 granted)
sheets  (5 pinned, 5 advertised, 5 granted)
slides  (5 pinned, 5 advertised, 5 granted)
calendar  (12 pinned, 12 advertised, 12 granted)
chat  (10 pinned, 10 advertised, 10 granted)
people  (3 pinned, 3 advertised, 3 granted)
tasks  (2 pinned, 2 advertised, 2 granted)
```

Which of them an agent may hold is each organization's decision, and it differs between organizations. A policy file of `allow`, `deny` and `review` rules records it, and the audit checks granted scopes against it:

```
$ ./mcp_scopes.sh audit no-permanent-delete.policy --granted
granted    gmail     DENY     gmail.messages.delete   (rule line 4)

pinned     54 allow, 2 deny, 0 review, 0 unlisted   (distinct scopes)
granted    54 allow, 2 deny, 0 review, 0 unlisted   (distinct scopes)
```

---

#### Step 8 — Enforce the Scopes in the Admin Console

The audit reports a scope outside policy. Enforcement lives in the Admin console under Security, API controls, App access control. Each OAuth client can be set to Trusted, Limited, Specific Google data or Blocked, per organizational unit. Specific Google data takes a scope list, and its dialog pre-fills only the scopes the console has seen the app request, so the MCP scopes are added one at a time with Add more OAuth scopes.

The same scope decision is therefore typed into the consent screen, the Admin console and the MCP client's own configuration.

---

#### Step 9 — Find the Agent in the Admin Console

The Admin console has a new section, AI and agents, with Agent access controls. On the organization tested it listed 9 agents, all Google agent platform agents. The Claude Code client, with Use this client for an AI-powered agent checked on its Google Cloud client page, is not on that list; the page sends every other connection to App access control, where the client is managed.

App access control lists it among 108 accessed apps, as a Web app under the consent screen's name, beside three other clients of the same project with the same name. Nothing in the row marks it as an agent.

The OAuth audit log has new columns for agent activity. Every grant and revoke from the Claude Code client records it as an action by a user:

| Column | Value on every Claude Code client event |
|---|---|
| By an agent | False |
| Agent ID | empty |
| User approved | empty |

The organization's Agent attribution setting, in beta under AI and agents, Settings, External agent access, offers Attribute to agent or user based on context (the default), Always attribute to the user and Always attribute to the agent. Switching it to Always attribute to the agent left the columns as they were. Both grants from the Claude Code client after the switch, on December 7 and December 10, 2026, read By an agent False with Agent ID and User approved empty, as did every other row on the page.

The confirmation rules Google described are present, under AI and agents, Settings, User review for external agents: sending, sharing and editing ask the user for approval unless the user chose to always allow, set per organizational unit or group. At general availability the servers deliver these approvals to the host through MCP form elicitation on `/mcp/v1`. Google's elicitation guide documents the stateless MCP protocol version `2026-07-28`, the version Claude Code 2.1.346 uses, and Claude Code declares form elicitation on every request. On the organization tested, no approval request ever arrived. External data access is set to Require user approval, and 34 of the 110 events between November 20, 2026 and January 31, 2027 were organized by accounts outside the organization. Every Calendar read whose results included one of them failed:

```
Cannot complete request because one or more events are restricted by DLP or grounding policies.
```

Google's guide says what the server should return for each setting. Sent directly with the same token and varying only the declared client capabilities, the same read returned something else:

| Setting and client | Google's guide | Measured |
|---|---|---|
| Require user approval, client declares form elicitation | an approval request (`input_required`) | ❌ error: "restricted by DLP or grounding policies" |
| Require user approval, client declares no elicitation | error `-32021`, client lacks elicitation | ⚠️ the external event, no prompt |
| Block, any client | `AdminPolicyBlock`: "Your administrator has blocked third-party agents…" | ❌ the same DLP or grounding error |
| Allow, client declares form elicitation | the event, no prompt | ✅ the event, no prompt |

The result does not depend on Claude Code: the request shape Google's guide recommends, `{"elicitation": {"form": {}}}`, failed the same way on `/mcp/v1` and `/mcp/v1self`, for both `list_events` and `list_calendars`. Each setting change took effect within a minute, and restoring Require user approval brought the error back. A saved Always allow choice, which the guide says applies to "the same agent", would have let every request through, and the requests that declared elicitation stayed blocked.

For a Claude Code user, one externally organized event in a date range fails the whole read with an error that names DLP, although the setting behind it is the user review rule; for the administrator account tested, the Data protection rules page answered "You don't have access". The other eight servers worked. An organization that keeps approval on for external data gets failed Calendar reads in Claude Code, and one that sets it to Allow gives up the prompt.

---

#### Step 10 — Check the Quota

Google's release notes put each project on the no-cost Standard Tier by default, capped at 5,000 requests per day, per project, per product, with no quota increases available on that tier. More requires the Scaled Tier, which bills MCP requests from the first one starting April 1, 2027.

The same notes say some MCP tools count as multiple requests because they make multiple API calls. Every user of an organization's OAuth client draws from the same project, so the ceiling is shared by all of them.

---

#### Step 11 — Track What Google Adds

Google adds scopes and services without notice to the client. The repository's `diff` compares what is pinned against what the servers advertise, and lists Workspace MCP services gcloud offers that are not set up:

```
$ ./mcp_scopes.sh diff --services
service   + classroommcp.googleapis.com   Google Classroom MCP API: offered by Google, not registered
service   + workspacemcp.googleapis.com   Workspace MCP API: offered by Google, not registered
```

Both services are in limited release, so the nine servers stay as they are. `diff` exits 1 when it finds anything, so it can run on a schedule.

---

#### Step 12 — Weigh the Workspace CLI

The Workspace CLI needs the same `*mcp.googleapis.com` services and the same AI-powered agent setting, and its OAuth model is simpler for one user. Personal mode creates a Desktop OAuth client for it. The CLI keeps one OAuth client and one signed-in account per OS user, merges each new `gwscli auth login` into the scopes already granted, and refreshes the access token from its cached refresh token. The guide asks for setup and sign-in in your own terminal, outside the agent.

On the machine tested, gwscli 1.0.6 held one cached token, with a refresh token, for six services:

```
$ gwscli auth status
Granted the following scopes:
  - https://www.googleapis.com/auth/calendar.events.readonly
  - https://www.googleapis.com/auth/calendar.readonly
  - https://www.googleapis.com/auth/documents.readonly
  - https://www.googleapis.com/auth/drive.file
  - https://www.googleapis.com/auth/drive.metadata.readonly
  - https://www.googleapis.com/auth/drive.readonly
  - https://www.googleapis.com/auth/gmail.labels.readonly
  - https://www.googleapis.com/auth/gmail.messages.readonly
  - https://www.googleapis.com/auth/spreadsheets.readonly
  - https://www.googleapis.com/auth/tasks.readonly
```

The CLI and the MCP servers share the organization-wide pieces: the project, the agent setting and the Admin console controls. What each user repeats differs: one incremental sign-in for the CLI, nine consent pages for the servers.

---

#### 🔎 Tip: Make Setup Safe to Re-run

A rollout runs setup many times. `bootstrap.sh` skips servers whose registration is unchanged and signs in only servers without a working token, so a second run on a healthy machine signs nothing in and revokes nothing.

---

#### 🔎 Tip: Audit What Google Granted

Pinned scopes are a request. `audit --granted` reads each token's scopes from Google, which is the set an agent can use.

---

#### 🔎 Tip: Keep the Policy in Your Own Repository

The example policies in the repository are starting points. An organization's policy belongs in its own repository, reviewed like any other security configuration, and ends with `review *` or `deny *` so a scope Google adds later waits for a decision.

---

#### Compare and Contrast

| Topic | Google's description | Measured with Claude Code |
|---|---|---|
| Setup | Quick setup, or a multi-user path | Quick setup covers one account; the multi-user path is console steps for every organization |
| Management | fully managed by Google | OAuth client created and handed out by the organization |
| Sign-in | scoped sign-in | nine sign-ins per user, one grant, one revoke takes all nine |
| Client | AI-powered agent setting required | ⚠️ a console checkbox on each client |
| Approvals | MCP form elicitation | ❌ no approval request; external calendar events return a DLP error to clients that declare elicitation |
| Terminal | Workspace CLI | 🟢 one incremental sign-in per user; ⚠️ shares the project's grant, so one revoke signs it out too |
| Scopes | least privilege | 27 in the guide, 56 advertised, typed into three places |
| Admin control | manage agents like apps | 🟢 per-client access and confirmation rules; ⚠️ managed under App access control, not the agent list |
| Audit | agent actions logged | ❌ OAuth log events record a user, even with Always attribute to the agent |
| Scale | Standard Tier free | ⚠️ one daily ceiling per product per project |

---

#### So, Which One?

For one developer, Quick setup plus `make setup` from the repository gives nine working servers that stay signed in. For an organization, plan the per-organization console work once, decide the scope policy before anyone signs in, enforce it per client in the Admin console, script the per-user steps, and budget for the Scaled Tier once usage approaches the daily ceiling. A revoke covers every client in a project, so tools that must stay signed in independently, such as the MCP servers and the Workspace CLI, belong in separate projects.

---

#### What Would Close the Gaps

- Client registration on Google's authorization server, which removes the console client and the secret on every machine.
- Offline access by default for clients marked as AI-powered agents.
- One sign-in for all Workspace servers, or one grant per server.
- One published scope list that matches what the servers advertise, with a changelog.
- Agent-marked OAuth clients in the Admin console's agent list and in the OAuth log's agent columns.
- A Claude Code section in the configuration guide.
- The approval request Google's guide documents, instead of a DLP error, when a client that declares elicitation reads external data, and the documented `-32021` error for a client that does not.

---

#### Summary

The goal of this article was to measure what deploying and configuring the Google Workspace MCP servers with Claude Code takes for an organization at general availability. The key to the assessment was following the OAuth client through every step, split into what an organization does once and what each user repeats, then checking each against Google's tools and Admin console. The results were:

- 🟢 **Nine servers work and stay signed in** with refresh tokens, once the client asks for offline access.
- 🟢 **Confirmation rules exist** in the Admin console, per organizational unit or group.
- 🟢 **Per-client scope enforcement exists**, through App access control.
- 🟢 **The Workspace CLI is generally available**, with one incremental sign-in per user.
- ❌ **The OAuth client is a console step**, must carry the AI-powered agent setting, and has no registration API behind it.
- ❌ **Nine sign-ins per user** in Claude Code, and one revoke takes all nine.
- ⚠️ **A revoke covers every client in the project**, as Google documents, so it signed out the Workspace CLI too.
- ❌ **The OAuth log's agent columns record the Claude Code client as a user**, even with Always attribute to the agent on.
- ❌ **Calendar approvals behaved unlike Google's guide**: under Require user approval, clients that declare elicitation got a DLP error instead of an approval request, and clients that do not got external events with no prompt.
- ⚠️ **Three scope lists disagree**, and each organization types its policy into three places.
- ⚠️ **One daily ceiling per product** is shared by every user of the project until it moves to paid usage.

Scope: one Google Workspace organization, one administrator account, one Google Cloud project with an Internal consent screen and one Web application OAuth client shared by all nine servers, Claude Code 2.1.337 on Linux, checked on December 6, 2026. Per-client scope enforcement was not exercised. The client's AI-powered agent setting was read on December 7, 2026, when Agent attribution was switched to Always attribute to the agent; the audit log was read again on December 11, 2026, covering grants on December 7 and 10. The log records grants and revokes, so tool calls themselves were not visible in it. The general availability guides were read again on December 11, 2026, with gwscli 1.0.6 on the same machine; the CLI was not signed in again after the revoke. The repository checks were re-run that day with Claude Code 2.1.346: 9 of 9 sign-ins valid, scopes unchanged, 8 of 9 test calls passing. External data access was switched to Allow, to Block and back to Require user approval that day; Allow was probed with Claude Code's request only. The approval results come from Calendar reads on one date holding one externally organized event; Gmail, Drive and Chat external data were not tested. A rollout to a second user and claude.ai organization connectors were not measured. Google's wording comes from its general availability posts and release notes as fetched December 6, 2026, and from the configuration and CLI guides as fetched December 11, 2026.

The strategy for using MCP with Google Workspace from Claude Code was validated with an incremental step by step approach.

---

#### References

* [workspace-mcp-claude | GitHub](https://github.com/xbill9/workspace-mcp-claude)
* [Configure the Google Workspace MCP servers | Google for Developers](https://developers.google.com/workspace/guides/configure-mcp-servers)
* [MCP servers, CLI, standardized usage tiers and admin policies | Google Workspace Updates](https://workspaceupdates.googleblog.com/2026/11/mcp-servers-cli-standardized-usage-tiers-now-available.html)
* [Built for trust and control | Google Workspace Blog](https://workspace.google.com/blog/product-announcements/built-for-trust-and-control-new-ai-agent-protections-and-developer-tools-in-google-workspace)
* [Google Workspace release notes | Google for Developers](https://developers.google.com/workspace/release-notes)
* [Use the Google Workspace command-line interface (CLI) | Google for Developers](https://developers.google.com/workspace/guides/workspace-cli)
* [Connect Claude Code to tools via MCP | Claude Code Docs](https://code.claude.com/docs/en/mcp)
* [Install and Use the Google Workspace CLI: gwscli on Linux, From curl to Agent Skills | dev.to](https://dev.to/gde/install-and-use-the-google-workspace-cli-gwscli-on-linux-from-curl-to-agent-skills-12dm)
* [Google Workspace MCP Is Generally Available: What Changed for Claude Code | dev.to](https://dev.to/gde/google-workspace-mcp-is-generally-available-what-changed-for-claude-code-59km)
* [MCP Configuration for Google Workspace with Claude Code | dev.to](https://dev.to/gde/mcp-configuration-for-google-workspace-with-claude-code-11om)
