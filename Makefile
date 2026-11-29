# Workspace MCP for Claude Code: setup scripts and the google-workspace-mcp plugin.

.PHONY: all help lint validate manifest check probe test clean

all: help

help:
	@echo "make lint      shellcheck on every .sh, ruff on the Python helpers"
	@echo "make validate  claude plugin validate on the marketplace and the plugin"
	@echo "make manifest  fail if plugin.json and marketplace.json carry different versions"
	@echo "make check     lint, validate and manifest"
	@echo "make probe     list each server's version and tools (network, no credentials)"
	@echo "make test      one read-only call per server (network, needs signed-in servers)"
	@echo "make clean     remove Python and ruff caches"

lint:
	find . -name '*.sh' -not -path './.git/*' -print0 | xargs -0 shellcheck -S warning
	ruff check .
	@echo "lint OK"

validate:
	claude plugin validate .
	claude plugin validate plugin

# The marketplace entry has no version today; this fails only if one is added
# and drifts from plugin.json (CLAUDE.md: bump both when releasing).
manifest:
	@python3 -c 'import json,sys; p=json.load(open("plugin/.claude-plugin/plugin.json"))["version"]; \
	m=[e.get("version") for e in json.load(open(".claude-plugin/marketplace.json")).get("plugins",[])]; \
	bad=[v for v in m if v not in (None,p)]; \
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
