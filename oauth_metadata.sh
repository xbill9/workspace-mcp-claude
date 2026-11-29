#!/bin/bash
# Wrapper: the script lives in the google-workspace-mcp skill.
exec "$(dirname "$0")/plugin/skills/google-workspace-mcp/scripts/oauth_metadata.sh" "$@"
