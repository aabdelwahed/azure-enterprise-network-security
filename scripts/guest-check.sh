#!/usr/bin/env bash
set -euo pipefail
# Run only on the dedicated development probe VM.
command -v curl >/dev/null || { echo 'curl required' >&2; exit 1; }
getent ahostsv4 example.com >/dev/null
getent ahostsv4 example.org >/dev/null
curl -fsS --connect-timeout 8 --max-time 20 https://example.com/ >/dev/null
printf '%s\n' 'PASS: approved HTTPS reached'
failed=0
for url in https://example.org/ http://10.1.1.10/; do
  if status=$(curl -sS -o /dev/null -w '%{http_code}' --connect-timeout 8 --max-time 15 "$url" 2>/dev/null); then
    case "$status" in
      403|470) echo "EXPECTED DENIAL RESPONSE ($status): $url; correlate with firewall logs" ;;
      *) echo "REVIEW: unexpected HTTP status $status for $url"; failed=1 ;;
    esac
  else
    echo "EXPECTED CONNECTION FAILURE: $url; correlate with firewall deny logs"
  fi
done
exit "$failed"
