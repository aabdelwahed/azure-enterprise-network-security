#!/usr/bin/env bash
set -euo pipefail
umask 077
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
out="$root/reports/live"
mkdir -p "$out"
cd "$root/terraform"
rg=$(terraform output -raw resource_group)
# Explicitly check that the CLI is targeting the state subscription.
vm_id=$(terraform output -json vm_ids | python3 -c 'import json,sys;print(json.load(sys.stdin)["prod-web"])')
expected=$(cut -d/ -f3 <<< "$vm_id")
actual=$(az account show --query id -o tsv)
[[ "$expected" == "$actual" ]] || { echo 'Subscription mismatch' >&2; exit 1; }
az network vnet list -g "$rg" -o json > "$out/vnets.json"
az network public-ip list -g "$rg" -o json > "$out/public-ips.json"
az network firewall list -g "$rg" -o json > "$out/firewalls.json"
az network firewall policy list -g "$rg" -o json > "$out/firewall-policies.json"
az network route-table list -g "$rg" -o json > "$out/route-tables.json"
az network nsg list -g "$rg" -o json > "$out/nsgs.json"
while IFS= read -r name; do
  az network vnet peering list -g "$rg" --vnet-name "$name" -o json > "$out/peering-$name.json"
done < <(az network vnet list -g "$rg" --query '[].name' -o tsv)
while IFS= read -r name; do
  az network nic show-effective-route-table -g "$rg" -n "$name" -o json > "$out/routes-$name.json"
  az network nic list-effective-nsg -g "$rg" -n "$name" -o json > "$out/nsg-$name.json"
done < <(terraform output -json nic_names | python3 -c 'import json,sys;print("\n".join(json.load(sys.stdin).values()))')
fw_id=$(az network firewall list -g "$rg" --query '[0].id' -o tsv)
az monitor diagnostic-settings list --resource "$fw_id" -o json > "$out/diagnostics.json"
printf 'Private inventory saved under reports/live; review before sharing.\n'
