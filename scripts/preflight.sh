#!/usr/bin/env bash
set -euo pipefail
region=${1:-eastus}
size=${2:-Standard_B2s}
for cmd in az terraform python3 ssh; do command -v "$cmd" >/dev/null || { echo "Missing $cmd" >&2; exit 1; }; done
az account show --query '{name:name,id:id}' -o table
terraform version
for ns in Microsoft.Network Microsoft.Compute Microsoft.OperationalInsights Microsoft.Insights; do
  az provider show --namespace "$ns" --query '{namespace:namespace,state:registrationState}' -o table
done
az vm list-skus --location "$region" --size "$size" --resource-type virtualMachines --query '[].{name:name,restrictions:restrictions}' -o json
printf '%s\n' 'Review quota, regional availability, costs and dedicated resource group before planning.'
