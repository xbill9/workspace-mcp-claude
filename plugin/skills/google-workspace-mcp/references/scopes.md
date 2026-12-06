# Scopes: check, track deltas, audit against a policy

`scripts/mcp_scopes.py` (root wrapper `./mcp_scopes.sh`) works on three sets
per server:

| Set | Source | Needs |
|---|---|---|
| **pinned** | `oauth.scopes` that `claude_setup.sh` registers (its `SERVERS` array) | nothing |
| **advertised** | `scopes_supported` in the server's protected-resource metadata, `https://<host>/.well-known/oauth-protected-resource/mcp/v1` | network, no credentials |
| **granted** | the `scope` field Google's tokeninfo returns for a stored token | a live sign-in |

Pinned is what Claude Code asks for. Advertised is what the server can use and
changes when Google adds tools. Granted is what Google actually handed out,
which is the set an audit cares about. Google's guide publishes a fourth list
(27 scopes on 2026-12-01, against 56 advertised); `install-friction.md` §5.

## Check

```bash
./mcp_scopes.sh show             # per server: P pinned, A advertised
./mcp_scopes.sh show --granted   # adds G, from Google's tokeninfo
```

## Deltas: new scopes, new services

```bash
./mcp_scopes.sh diff             # + advertised not pinned, - pinned no longer advertised
./mcp_scopes.sh diff --services  # also Workspace MCP services gcloud offers that are not registered
```

`diff` exits 1 when it finds anything, so it can run from cron or CI. On
2026-12-06 `--services` reported `classroommcp.googleapis.com` and
`workspacemcp.googleapis.com` (it takes about a minute: `gcloud services list
--available`). A new service still needs the steps in the project `CLAUDE.md`
("Adding a Workspace product"); its advertised scopes then go through the
policy like any other.

Run `diff` before anyone signs in. Widening scopes afterwards means signing
the changed servers in again.

## Audit against a policy

Each organization decides what it allows, so the rules live in a policy file,
not in the scripts:

```
# first match wins; a glob without :// is relative to https://www.googleapis.com/auth/
deny   https://mail.google.com/
deny   gmail.messages.delete
allow  *.readonly
allow  tasks
review *          # anything new waits for a decision
```

| Rule | `audit` | `pin` |
|---|---|---|
| `allow` | passes | pinned when advertised |
| `deny` | fails | left out |
| `review` | fails (undecided) | left out until someone decides |
| no match (`unlisted`) | fails | left out |

```bash
./mcp_scopes.sh baseline > org.policy                 # snapshot: allow exactly what is pinned, review the rest
./mcp_scopes.sh audit org.policy                      # pinned
./mcp_scopes.sh audit org.policy --granted            # and what Google granted
./mcp_scopes.sh audit org.policy --advertised         # and show what new advertised scopes the policy would do
./mcp_scopes.sh pin org.policy                        # dry run: pinned := advertised and allowed
./mcp_scopes.sh pin org.policy --write                # rewrite claude_setup.sh, then
./claude_setup.sh <changed servers>                   # re-register only those, and sign them in
```

`audit` exits 1 on any `deny`, `review` or unlisted scope in the pinned or
granted sets. Advertised scopes are reported but never fail it: a scope Google
adds is not a violation until someone pins it.

A typical delta: Google adds a scope; `diff` shows `+`; `audit --advertised`
shows how the policy classifies it; under `review *` it stays out until
someone adds an `allow` or `deny` line; `pin --write` then picks it up or not.

Example policies in `policies/`:

| File | Rules |
|---|---|
| `baseline.policy` | allow exactly the 56 scopes pinned on 2026-12-06, `review *` |
| `no-permanent-delete.policy` | deny `https://mail.google.com/` and `gmail.messages.delete`, allow the rest |
| `readonly.policy` | `*.readonly`, `gmail.metadata`, free/busy and `userinfo.profile`; deny the rest |

## What enforces it

- **Each token carries its server's pinned scopes.** Measured 2026-12-06
  after signing in all nine: every server's token carried exactly its pinned
  set (Gmail 20, Calendar 12, Chat 10, Docs/Sheets/Slides 5, Drive and People
  3, Tasks 2), 56 distinct in all. tokeninfo reports `profile` for
  `userinfo.profile`; the tool maps it. Narrowing a pin and signing that server
  in again is therefore enough to narrow what its token can do. `audit
  --granted` is the check that a sign-in matched the policy.
- **The consent screen did not enforce its list.** On 2026-11-29 an Internal
  consent screen granted all 56 scopes while its Data Access page listed only
  the guide's (`general-availability.md`). Quick setup has no consent-screen
  scope list at all.
- Not checked here: Workspace admin controls over which OAuth clients and
  scopes users may grant. An org that needs enforcement rather than detection
  should look there.
