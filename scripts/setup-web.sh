#!/usr/bin/env bash
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo 'Run with sudo on the dedicated Ubuntu web VM' >&2; exit 1; }
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y nginx curl
printf '%s\n' 'Azure Enterprise Network Security' > /var/www/html/index.html
systemctl enable --now nginx
nginx -t
curl -fsS http://127.0.0.1/ | grep -F 'Azure Enterprise Network Security'
