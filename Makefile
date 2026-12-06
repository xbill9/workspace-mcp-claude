# Workspace MCP for Claude Code: setup scripts and the google-workspace-mcp plugin.

.PHONY: all help setup status scopes audit install lint validate manifest check probe test clean

all: help

help:
	@echo "make setup     turn on APIs, install the downloaded OAuth client, register, sign in what needs it"
	@echo "make status    which servers hold a sign-in Google still accepts"
	@echo "make scopes    new advertised scopes and unregistered Workspace MCP services (network, gcloud)"
	@echo "make audit POLICY=file   pinned and granted scopes against your org policy"
	@echo "make install   install the google-workspace-mcp plugin from this checkout (user scope)"
	@echo "make lint      shellcheck on every .sh, ruff on the Python helpers"
	@echo "make validate  claude plugin validate on the marketplace and the plugin"
	@echo "make manifest  fail if plugin.json and marketplace.json carry different versions"
	@echo "make check     lint, validate and manifest"
	@echo "make probe     list each server's version and tools (network, no credentials)"
	@echo "make test      one read-only call per server (network, needs signed-in servers)"
	@echo "make clean     remove Python and ruff caches"

# Safe to re-run: keeps unchanged servers and their sign-ins.
setup:
	./bootstrap.sh

status:
	./mcp_status.sh --verify

scopes:
	./mcp_scopes.sh diff --services

# No default: each organization supplies its own policy file.
audit:
	@test -n "$(POLICY)" || { echo "usage: make audit POLICY=path/to/your-org.policy (examples in plugin/skills/google-workspace-mcp/policies/)"; exit 2; }
	./mcp_scopes.sh audit $(POLICY) --granted

# Registers this checkout as the workspace-mcp-claude marketplace (a no-op once
# added), refreshes it, and reinstalls so a version bump is picked up. It does
# not run claude_setup.sh: that re-registers the servers and deletes their tokens.
install: validate
	claude plugin marketplace list | grep -q '^  ❯ workspace-mcp-claude$$' || claude plugin marketplace add $(CURDIR)
	claude plugin marketplace update workspace-mcp-claude
	-claude plugin uninstall --keep-data --scope user google-workspace-mcp@workspace-mcp-claude
	claude plugin install --scope user google-workspace-mcp@workspace-mcp-claude

lint:
	find . -name '*.sh' -not -path './.git/*' -print0 | xargs -0 shellcheck -S warning
	ruff check .
	@echo "lint OK"

validate:
	claude plugin validate .
	claude plugin validate plugin

# CLAUDE.md: bump both when releasing. The marketplace keeps its version under
# metadata; a per-plugin version, if one is ever added, must match too.
manifest:
	@python3 -c 'import json,sys; p=json.load(open("plugin/.claude-plugin/plugin.json"))["version"]; \
	m=json.load(open(".claude-plugin/marketplace.json")); \
	vs=[m.get("metadata",{}).get("version")]+[e.get("version") for e in m.get("plugins",[]) if e.get("version")]; \
	bad=[v for v in vs if v!=p]; \
	sys.exit(f"version mismatch: plugin.json {p}, marketplace.json {bad}") if bad else print("manifest OK:", p)'

check: lint validate manifest

# probe and test reach Google, so they stay out of check.
probe:
	./mcp_probe.sh

test:
	./mcp_test.sh

clean:
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	rm -rf .ruff_cache
