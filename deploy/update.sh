#!/usr/bin/env bash
# Update the ReelForge server to the latest version (keeps your videos, keys and settings).
set -euo pipefail
cd "$(dirname "$0")"
git -C .. pull --ff-only
SUDO=""; docker ps >/dev/null 2>&1 || SUDO="sudo"
$SUDO docker compose --env-file .env up -d --build
$SUDO docker image prune -f
echo "Updated. Check: curl -s https://\$(grep DOMAIN .env | cut -d= -f2)/api/health"
