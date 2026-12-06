#!/usr/bin/env python3
"""Check, diff, audit and pin the OAuth scopes of the Workspace MCP servers.

  mcp_scopes.py show [--granted]        pinned, advertised and granted scopes per server
  mcp_scopes.py diff [--services]       advertised vs pinned; --services also lists
                                        Workspace MCP services gcloud offers that
                                        claude_setup.sh does not register (slow)
  mcp_scopes.py baseline                print a policy that allows exactly what is pinned
  mcp_scopes.py audit POLICY [--granted] [--advertised]
                                        check pinned (and granted, advertised) scopes
                                        against an org policy
  mcp_scopes.py pin POLICY [--write]    pinned set = advertised scopes the policy allows;
                                        --write updates claude_setup.sh

Three sets per server:
  pinned      oauth.scopes that claude_setup.sh registers (its SERVERS array)
  advertised  scopes_supported in the server's protected-resource metadata
              (public, no credentials)
  granted     what Google says a stored token carries (tokeninfo); needs a
              live sign-in. Tokens go only to Google, and are never printed.

Policy file: one rule per line, first match wins, '#' starts a comment.
  allow  <glob>     may be pinned and granted
  deny   <glob>     must not be pinned or granted
  review <glob>     undecided: kept out of `pin`, reported by `audit`
A glob without '://' is relative to https://www.googleapis.com/auth/, so
'*.readonly' and 'gmail.send' work. A scope no rule matches is 'unlisted';
end a policy with 'review *' or 'deny *' to decide that case explicitly.

Exit status: diff and audit exit 1 when they find something, so they can run
from cron or CI.
"""
import fnmatch
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
SETUP = os.environ.get("CLAUDE_SETUP_SH") or os.path.join(HERE, "claude_setup.sh")
G = "https://www.googleapis.com/auth/"
# tokeninfo reports OIDC short names for the userinfo scopes
ALIASES = {"profile": G + "userinfo.profile", "email": G + "userinfo.email"}


def short(scope):
    return scope.removeprefix(G)


def full(scope):
    return scope if "://" in scope else G + scope


def pinned():
    """name -> (url, [scopes]) from the SERVERS array in claude_setup.sh."""
    text = Path(SETUP).read_text()
    block = re.search(r"^SERVERS=\(\n(.*?)^\)", text, re.DOTALL | re.MULTILINE).group(1)
    out = {}
    for line in re.findall(r'^\s*"([^"]+)"', block, re.MULTILINE):
        name, url, scopes = line.split("|", 2)
        out[name] = (url, [s.replace("$G/", G) for s in scopes.split()])
    return out


def advertised(url):
    parts = urllib.parse.urlsplit(url)
    meta = f"{parts.scheme}://{parts.netloc}/.well-known/oauth-protected-resource{parts.path}"
    try:
        with urllib.request.urlopen(meta, timeout=15) as r:
            return json.load(r).get("scopes_supported", [])
    except (urllib.error.URLError, ValueError, OSError) as e:
        sys.exit(f"Error: cannot read {meta}: {e}")


def granted():
    """name -> [scopes] for each stored token Google still accepts."""
    try:
        store = json.loads(Path("~/.claude/.credentials.json").expanduser().read_text()).get("mcpOAuth", {})
    except (OSError, ValueError):
        return {}
    out = {}
    for key, entry in store.items():
        if not isinstance(entry, dict) or not entry.get("accessToken"):
            continue
        name = entry.get("serverName") or key.split("|")[0]
        data = urllib.parse.urlencode({"access_token": entry["accessToken"]}).encode()
        try:
            with urllib.request.urlopen("https://oauth2.googleapis.com/tokeninfo", data=data, timeout=15) as r:
                out[name] = list(dict.fromkeys(ALIASES.get(x, x) for x in json.load(r).get("scope", "").split()))
        except urllib.error.HTTPError:
            pass  # expired or revoked: no grant to report
    return out


def load_policy(path):
    if os.path.dirname(os.path.abspath(path)) == os.path.join(os.path.dirname(HERE), "policies"):
        print(f"Note: {os.path.basename(path)} is an example policy, not a recommendation; "
              "use your organization's own (references/scopes.md).\n")
    rules = []
    for n, line in enumerate(Path(path).read_text().splitlines(), 1):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) != 2 or parts[0] not in ("allow", "deny", "review"):
            sys.exit(f"{path}:{n}: expected 'allow|deny|review <glob>', got: {line}")
        rules.append((parts[0], full(parts[1]) if parts[1] != "*" else "*", n))
    return rules


def decide(rules, scope):
    for action, glob, n in rules:
        if fnmatch.fnmatchcase(scope, glob):
            return action, n
    return "unlisted", None


def cmd_show(args):
    servers = pinned()
    grant = granted() if "--granted" in args else {}
    for name, (url, pins) in servers.items():
        adv = advertised(url)
        print(f"\n{name}  ({len(pins)} pinned, {len(adv)} advertised"
              + (f", {len(grant[name])} granted" if name in grant else "") + ")")
        for s in sorted(set(pins) | set(adv) | set(grant.get(name, [])), key=short):
            marks = ("P" if s in pins else "-") + ("A" if s in adv else "-")
            if grant:
                marks += "G" if s in grant.get(name, []) else "-"
            print(f"  {marks}  {short(s)}")
    print("\nP pinned by claude_setup.sh, A advertised by the server"
          + (", G granted by Google (live token)" if grant else ""))
    if "--granted" in args and not grant:
        print("No live token to read granted scopes from; sign in first (mcp_status.sh --verify).")


def cmd_diff(args):
    servers = pinned()
    found = 0
    for name, (url, pins) in servers.items():
        adv = advertised(url)
        new = [s for s in adv if s not in pins]
        gone = [s for s in pins if s not in adv]
        for s in new:
            print(f"{name:<9} + {short(s)}   advertised, not pinned")
        for s in gone:
            print(f"{name:<9} - {short(s)}   pinned, no longer advertised")
        found += len(new) + len(gone)
    if "--services" in args:
        project = os.environ.get("GOOGLE_CLOUD_PROJECT") or subprocess.run(
            ["gcloud", "config", "get-value", "project"], capture_output=True, text=True, check=False).stdout.strip()
        res = subprocess.run(["gcloud", "services", "list", "--available", f"--project={project}",
                              "--filter=name~mcp.googleapis.com", "--format=value(config.name,config.title)"],
                             capture_output=True, text=True, check=False)
        if res.returncode:
            sys.exit(f"Error: gcloud services list failed: {res.stderr.strip()}")
        hosts = {urllib.parse.urlsplit(u).netloc for u, _ in servers.values()}
        for line in res.stdout.splitlines():
            svc, _, title = line.partition("\t")
            if svc not in hosts:
                print(f"service   + {svc}   {title}: offered by Google, not registered")
                found += 1
    if not found:
        print("No scope deltas: every server advertises exactly what is pinned.")
    sys.exit(1 if found else 0)


def cmd_baseline(args):
    seen = []
    for _, pins in pinned().values():
        seen += [s for s in pins if s not in seen]
    print("# Workspace MCP scope policy. First match wins.")
    print("# Generated from the scopes claude_setup.sh pins. A starting point only:")
    print("# your organization decides what to allow, deny or review (references/scopes.md).")
    print("# allow: may be pinned/granted. deny: must not be. review: undecided.")
    for s in sorted(seen, key=short):
        print(f"allow  {short(s)}")
    print("review *   # anything new waits for a decision")


def cmd_audit(args):
    rules = load_policy(args[0])
    servers = pinned()
    sets = {"pinned": {n: p for n, (_, p) in servers.items()}}
    if "--granted" in args:
        sets["granted"] = granted()
        if not sets["granted"]:
            print("No live token: granted scopes not checked.")
    if "--advertised" in args:
        sets["advertised"] = {n: advertised(u) for n, (u, _) in servers.items()}
    bad = 0
    counts = {}
    for kind, per in sets.items():
        for name, scopes in per.items():
            for s in scopes:
                action, line = decide(rules, s)
                counts.setdefault((kind, action), set()).add(s)
                # advertised scopes only matter if they would be pinned; report, do not fail
                if action == "allow" or (kind == "advertised" and s in sets["pinned"].get(name, [])):
                    continue
                rule = f"rule line {line}" if line else "no rule"
                print(f"{kind:<10} {name:<9} {action.upper():<8} {short(s)}   ({rule})")
                bad += kind != "advertised"
    print()
    for kind in sets:
        row = ", ".join(f"{len(counts.get((kind, a), ()))} {a}" for a in ("allow", "deny", "review", "unlisted"))
        print(f"{kind:<10} {row}   (distinct scopes)")
    print(f"\n{'FAIL' if bad else 'PASS'}: {bad} pinned or granted scope(s) not allowed by {args[0]}.")
    sys.exit(1 if bad else 0)


def cmd_pin(args):
    rules = load_policy(args[0])
    servers = pinned()
    changed = {}
    for name, (url, pins) in servers.items():
        adv = advertised(url)
        keep = [s for s in pins if s in adv and decide(rules, s)[0] == "allow"]
        keep += [s for s in adv if s not in keep and decide(rules, s)[0] == "allow"]
        if keep != pins:
            changed[name] = keep
            for s in keep:
                if s not in pins:
                    print(f"{name:<9} + {short(s)}")
            for s in pins:
                if s not in keep:
                    print(f"{name:<9} - {short(s)}   ({decide(rules, s)[0] if s in adv else 'no longer advertised'})")
        if not keep:
            print(f"{name:<9} ! the policy allows none of its scopes; it would be registered with none")
    if not changed:
        print("Pinned scopes already match the policy.")
        return
    if "--write" not in args:
        print("\nDry run. Add --write to update claude_setup.sh.")
        return
    text = Path(SETUP).read_text()
    for name, keep in changed.items():
        scopes = " ".join(s.replace(G, "$G/") for s in keep)
        text = re.sub(rf'^(\s*"{re.escape(name)}\|[^|]+\|)[^"]*(")', lambda m, sc=scopes: m.group(1) + sc + m.group(2),
                      text, count=1, flags=re.MULTILINE)
    Path(SETUP).write_text(text)
    names = " ".join(changed)
    print(f"\nUpdated {SETUP}.")
    print("Next, outside Claude Code's sessions:")
    print(f"  claude_setup.sh {names}     # re-registers only these; their sign-ins are cleared")
    print("  then sign them in (bootstrap.sh does only the ones that need it)")
    print("Widened scopes also belong on the consent screen's Data Access page "
          "(references/console-setup.md section 2), unless you used Quick setup.")


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        sys.exit(0)
    cmd, args = sys.argv[1], sys.argv[2:]
    fns = {"show": cmd_show, "diff": cmd_diff, "baseline": cmd_baseline, "audit": cmd_audit, "pin": cmd_pin}
    if cmd not in fns or (cmd in ("audit", "pin") and not args):
        sys.exit(__doc__.strip())
    fns[cmd](args)


if __name__ == "__main__":
    main()
