#!/bin/bash

# Publish a copy of Google's OAuth metadata whose authorization endpoint asks
# for offline access, so Claude Code's Workspace sign-ins come with a refresh
# token and renew on their own instead of lasting an hour.
#
# Claude Code builds the sign-in URL from the metadata's
# `authorization_endpoint` and keeps any query string already in it. Pointing
# each server's `oauth.authServerMetadataUrl` at this copy therefore adds
# `access_type=offline&prompt=consent`, the two parameters Google requires
# before it issues a refresh token. Everything else is Google's own metadata.
#
# Claude Code fetches the copy at every sign-in and every token renewal, so it
# must stay reachable over https. It is served from a public Cloud Storage
# object; it holds nothing secret.
#
# Environment (all optional):
#   GOOGLE_CLOUD_PROJECT  project for the bucket (default: ~/project_id.txt)
#   METADATA_BUCKET       bucket name (default: <project>-oauth-metadata)
#   METADATA_LOCATION     bucket location (default: us-central1)
#
# Writes the public URL to ~/oauth_metadata_url.txt, which claude_setup.sh reads.

set -euo pipefail

PROJECT=${GOOGLE_CLOUD_PROJECT:-$(cat "$HOME/project_id.txt" 2>/dev/null || true)}
if [ -z "$PROJECT" ]; then
    echo "Error: no project. Set GOOGLE_CLOUD_PROJECT or write ~/project_id.txt."
    exit 1
fi
BUCKET=${METADATA_BUCKET:-$PROJECT-oauth-metadata}
LOCATION=${METADATA_LOCATION:-us-central1}
OBJECT=google-offline.json
URL="https://storage.googleapis.com/$BUCKET/$OBJECT"

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

curl -fsS https://accounts.google.com/.well-known/openid-configuration -o "$TMP/google.json"
python3 - "$TMP/google.json" "$TMP/$OBJECT" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1]))
endpoint = d["authorization_endpoint"].split("?")[0]
d["authorization_endpoint"] = endpoint + "?access_type=offline&prompt=consent"
with open(sys.argv[2], "w") as f:
    json.dump(d, f, indent=2)
print("authorization_endpoint:", d["authorization_endpoint"])
EOF

if ! gcloud storage buckets describe "gs://$BUCKET" --project="$PROJECT" --format="value(name)" > /dev/null 2>&1; then
    gcloud storage buckets create "gs://$BUCKET" --project="$PROJECT" --location="$LOCATION" \
        --uniform-bucket-level-access --no-public-access-prevention --quiet
    gcloud storage buckets add-iam-policy-binding "gs://$BUCKET" --project="$PROJECT" \
        --member=allUsers --role=roles/storage.objectViewer --quiet --format="value(etag)" > /dev/null
fi

gcloud storage cp "$TMP/$OBJECT" "gs://$BUCKET/$OBJECT" --project="$PROJECT" \
    --content-type=application/json --cache-control=no-cache --quiet

if ! curl -fsS "$URL" | python3 -c 'import json,sys; assert "access_type=offline" in json.load(sys.stdin)["authorization_endpoint"]'; then
    echo "Error: $URL is not publicly readable with the offline endpoint."
    exit 1
fi

echo "$URL" > "$HOME/oauth_metadata_url.txt"
echo "Published $URL"
echo "Saved to ~/oauth_metadata_url.txt. Next: ./claude_setup.sh, then sign each server in once."
