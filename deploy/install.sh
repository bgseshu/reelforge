#!/usr/bin/env bash
# ReelForge free server installer (Ubuntu 22.04/24.04, e.g. Oracle Cloud Always Free).
# Usage (on the server):  curl -fsSL https://raw.githubusercontent.com/<you>/reelforge/main/deploy/install.sh | bash
set -euo pipefail

REPO="${REELFORGE_REPO:-https://github.com/reelforge/reelforge.git}"
DIR="$HOME/reelforge"

say() { printf "\n\033[1;35m==> %s\033[0m\n" "$*"; }

say "Installing Docker (if needed)"
if ! command -v docker >/dev/null; then
  curl -fsSL https://get.docker.com | sudo sh
  sudo usermod -aG docker "$USER" || true
fi
SUDO=""; docker ps >/dev/null 2>&1 || SUDO="sudo"

say "Opening the web ports on this machine's firewall"
if command -v ufw >/dev/null && sudo ufw status | grep -q active; then sudo ufw allow 80,443/tcp; fi
# Oracle Ubuntu images use iptables rules that block 80/443 by default
if sudo iptables -L INPUT -n 2>/dev/null | grep -q "REJECT"; then
  sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT
  sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 443 -j ACCEPT
  sudo sh -c 'command -v netfilter-persistent >/dev/null && netfilter-persistent save' || true
fi

say "Downloading ReelForge"
if [ -d "$DIR/.git" ]; then git -C "$DIR" pull --ff-only; else git clone --depth 1 "$REPO" "$DIR"; fi
cd "$DIR/deploy"

if [ ! -f .env ]; then
  IP=$(curl -fsS https://api.ipify.org || hostname -I | awk '{print $1}')
  echo
  echo "Your server's public IP is: $IP"
  echo "Enter your free domain name (e.g. myreels.duckdns.org - see the hosting guide),"
  read -r -p "or press Enter to use $IP.sslip.io automatically: " DOMAIN </dev/tty || true
  DOMAIN=${DOMAIN:-$IP.sslip.io}
  TOKEN=$(head -c 24 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 32)
  cat > .env <<ENV
DOMAIN=$DOMAIN
REELFORGE_API_TOKEN=$TOKEN
REELFORGE_CORS_ORIGINS=*
SEARXNG_SECRET=$(head -c 24 /dev/urandom | base64 | tr -dc 'A-Za-z0-9')
ENV
  chmod 600 .env
fi
sed -i "s/change-me/$(grep SEARXNG_SECRET .env | cut -d= -f2)/" searxng/settings.yml 2>/dev/null || true

say "Building and starting (first time takes 5-10 minutes)"
$SUDO docker compose --env-file .env up -d --build

. ./.env
say "Waiting for the server to answer"
for i in $(seq 1 60); do curl -fsk "https://$DOMAIN/api/health" >/dev/null 2>&1 && break; sleep 5; done

cat <<DONE

==========================================================
  ReelForge server is running!

  Server address:  https://$DOMAIN
  Access token:    $REELFORGE_API_TOKEN

  Next: open the ReelForge app -> Settings -> Connection,
  paste these two values, then add your free AI keys.
  (Keep the token private. Show it again: cat ~/reelforge/deploy/.env)
==========================================================
DONE
