# Known issues: sign-in

Two limits on how long Claude Code stays signed in to the Workspace MCP
servers, measured on 2026-10-04 and 2026-10-06 with Claude Code 2.1.289 and
2.1.291, one Web application OAuth client shared by all eight servers, and an
Internal consent screen. §1 has a fix (below); §2 does not, plan around it.

## 1. Sign-ins last about an hour

**Fixed 2026-11-29 (Claude Code 2.1.332):** `oauth_metadata.sh` publishes a
copy of Google's OAuth metadata whose `authorization_endpoint` is
`https://accounts.google.com/o/oauth2/v2/auth?access_type=offline&prompt=consent`,
and `claude_setup.sh` points every server's `oauth.authServerMetadataUrl` at
it. Claude Code builds the sign-in URL with `new URL(authorization_endpoint)`
and `searchParams.set` for its own parameters, so the two added ones survive.
Measured on Gmail: the sign-in stored a `refreshToken`; with `expiresAt` forced
into the past, a Gmail call passed and Claude Code saved a new access token
with the same refresh token, no browser. Claude Code fetches the metadata at
every renewal too (one fetch logged per renewal), and with the metadata
unreachable the call hung until killed at 150 s with no renewal, so the copy
must stay served over https. Re-running `claude_setup.sh` deletes the stored
tokens, so every server needs one sign-in afterwards. Not yet measured:
whether renewing one server's token affects another's.

Since 2026-12-06 `claude_setup.sh` defaults to the copy committed at
`plugin/oauth/google-offline.json`, served from GitHub
(`raw.githubusercontent.com`), so no bucket is needed; `oauth_metadata.sh`
remains for a self-hosted copy. A test server pointed at the GitHub URL got a
sign-in URL with `access_type=offline` and `prompt=consent`; a renewal through
it has not been measured yet. `claude_setup.sh` now leaves unchanged servers
registered, so re-running it no longer deletes their tokens.

Also 2026-12-06: Google's authorization endpoint accepted
`gmail.readonly offline_access` (it redirected to sign-in, where
`bogus_scope_xyz` got `invalid_scope`). The guide says `offline_access` is a
way to get a refresh token. Not measured: whether a completed sign-in with it
returns one, which would make the metadata copy unnecessary.

Without the metadata copy, the limit below still applies.

Google returns an access token and no refresh token, so Claude Code cannot
renew a sign-in. Each server needs signing in again about an hour after its
last sign-in.

Evidence:

- Every Workspace entry in Claude Code's credential store has `accessToken`
  and `expiresAt` and no `refreshToken`; `expiresAt` is one hour after
  sign-in.
- The authorization URL Claude Code builds carries `response_type`,
  `client_id`, PKCE, `redirect_uri`, `state`, `scope` and `resource`, and no
  `access_type=offline`, which is the parameter Google requires before it
  issues a refresh token.
- Google's metadata does not advertise an `offline_access` scope, so Claude
  Code's automatic `offline_access` request does not apply. Claude Code adds
  `offline_access` only when the authorization server's `scopes_supported`
  lists it; `accounts.google.com` lists `openid`, `email` and `profile` in
  its OpenID configuration and no `scopes_supported` in its OAuth metadata.
- Google rejects the scope outright. A sign-in request with
  `gmail.readonly offline_access` returns `invalid_scope` ("Some requested
  scopes were invalid. {valid=[…gmail.readonly], invalid=[offline_access]}"),
  the same answer as for a made-up scope, while `gmail.readonly` alone reaches
  the sign-in page (2026-10-06). So do not add `offline_access` to the pinned
  scopes in `claude_setup.sh`: Claude Code would send it, and every sign-in
  would fail.
- Claude Code's `oauth` server config accepts `clientId`, `callbackPort`,
  `scopes` and `authServerMetadataUrl`; none of them adds an authorization
  parameter.
- The same Gmail sign-in made outside Claude Code (`oauth_probe.py`) with
  `access_type=offline&prompt=consent` added returned a refresh token, and
  that refresh token returned a new access token without a browser
  (2026-10-06). The missing parameter is the whole gap.

## 2. Signing a server in again revokes every server's token

Starting a new sign-in for a server whose token still works makes Claude Code
revoke that token at Google's revocation endpoint, and Google revokes the
whole grant for the OAuth client: every server's access token, and any refresh
token, all at once. All nine servers share one OAuth client, so to Google
they are one app with one grant. Measured on 2026-10-06 with Claude Code
2.1.291.

Evidence:

| Step | Result (Google tokeninfo) |
|---|---|
| Gmail, then People, then People again, signed in outside Claude Code (`oauth_probe.py`) | Gmail valid after both People sign-ins |
| Revoke one People access token | Gmail and both People tokens rejected |
| Fresh Gmail and Drive; revoke the Drive access token | Gmail rejected too |
| Gmail and Drive signed in through Claude Code; `claude mcp login drive` started | Gmail `revoked` with 58 minutes left |
| A Gmail refresh token issued before these revocations | `Token has been expired or revoked` |

After a revocation, Google shows the full permissions page again on the next
sign-in of every server, because the grant is gone.

A sign-in on its own revokes nothing; the revoke of the old token does. A
server whose token is already revoked can be signed in again on its own: on
2026-10-04, seven sign-ins in a row after a revocation cancelled nothing. An
expired token should behave the same, since Google rejects it outright. The 2026-10-04 runs
pointed at People only because People was the one server re-signed while its
token still worked: the other seven had already been revoked by then.

After a revocation, Claude Code's debug log shows
`Failed to fetch tools: Unauthorized` for the affected servers, and their tools
are missing from new sessions.

### Why it is easy to miss

- `claude mcp list` keeps showing `✔ Connected`: these servers answer the
  connection handshake without a valid token.
- The stored expiry time still shows minutes left.
- In a session, the server's tools are simply absent, so Claude reports that
  it has no Gmail or Drive tools rather than an authentication error.

`mcp_status.sh --verify` asks Google about each token and reports `revoked`.
`mcp_test.sh` reports the server as `NOT CALLED` (tools never loaded) or
`FAIL`.

## Working with these limits

- Run `oauth_metadata.sh` once, then `claude_setup.sh`, so sign-ins renew
  (§1). The rest of this list is about §2, and about §1 without the copy.
- Sign all nine in together, in any order, once their tokens have expired;
  then run `mcp_status.sh --verify` and `mcp_test.sh` straight away.
- To change one server's scopes, re-register only that server
  (`claude mcp remove <name>`, then `claude mcp add-json --client-secret` with
  the entry from `claude_setup.sh`) and sign it in. Removing it clears only its
  own token: on 2026-11-29 the other eight stayed `valid` before and after, and
  after the new sign-in. Re-running the whole `claude_setup.sh` clears all nine.
- Never sign in again a server whose token still works: it signs every server
  out. A server whose token is `revoked` (or `expired`) can be signed in on
  its own.
- `mcp_login.sh start` revokes the server's current token immediately, and
  with it every other server's, whether or not the new sign-in finishes.
- Before a working session, run `mcp_status.sh --verify`; if any token is
  `revoked` or `expired`, sign in the ones that are.

## Getting past the hour (tested 2026-10-06, Gmail only, Claude Code 2.1.292)

These keep a refresh token outside Claude Code; see
`docs/article/devto-claude-code-google-refresh-token.md` for the tradeoffs.

- `headersHelper` with `docs/article/token_header.py` and a refresh token from
  `oauth_probe.py signin … access_type=offline prompt=consent`: works. The
  helper must refresh on every call, because Claude Code calls it only at
  connect and did not call it again when `tools/list` was refused; a reused
  stale token left the server connected with no tools.
- A local proxy, `docs/article/token_proxy.py`, with the server registered as
  `http://127.0.0.1:8790/<name>/mcp/v1`: works, and refreshes and retries on
  Google's `401`.
- `gcloud auth application-default login --client-id-file`: requires the
  `cloud-platform` scope and a Desktop OAuth client; the Web client is
  rejected.

## Other MCP clients share the grant

Codex CLI, Antigravity CLI and Gemini CLI configured with this same OAuth
client are, to Google, the same app, and the revocation in §2 reaches them
too: on 2026-10-06, revoking one Codex access token also invalidated
Antigravity's access and refresh tokens. Codex sends the same authorization
request as Claude Code and its sign-ins last an hour; Antigravity sends
`access_type=offline`, keeps a refresh token and renews, but requests full
Gmail access (`https://mail.google.com/`). See `clients.md`.

## Options not yet tested

- One OAuth client per server, so no two servers share a grant and a revoke
  reaches only its own server.
- Claude.ai or Claude Desktop custom connectors, which run their own OAuth
  flow through `https://claude.ai/api/mcp/auth_callback`.
