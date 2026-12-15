# Implementation and validation guide

## 1. Prerequisites and cost

Use an isolated Azure lab subscription with permission to create resource groups, network, compute and Log Analytics resources. Do not reuse a production VNet or resource group. Install Azure CLI, Terraform >=1.9 <2, Python 3 and OpenSSH. Review current pricing for Azure Firewall Premium, Bastion Standard, public IPs, two VMs, disks, log ingestion and egress. Stopping VMs does not stop firewall/Bastion billing. Use Azure Cost Management budgets (alerts, not hard caps). Check regional SKU/quota and provider registration. Never deploy automatically from a pull request.

```bash
az login
az account set --subscription YOUR_LAB_SUBSCRIPTION_ID
az account show --query '{name:name,id:id}' -o table
bash scripts/preflight.sh eastus Standard_B2s
ssh-keygen -t ed25519 -f ~/.ssh/ens-lab -C ens-lab
```

Keep the private key local and protected by a passphrase. The example subscription ID is a placeholder. Use the exact same subscription in the CLI and Terraform inputs. Do not commit `.tfvars.json`, plans, state, private keys or evidence.

## 2. Configure and plan

```bash
cd terraform
cp lab.tfvars.example.json lab.tfvars.json
chmod 600 lab.tfvars.json
# Edit subscription_id, region, prefix and public-key path.
terraform init
terraform fmt -check
terraform validate
terraform plan -var-file=lab.tfvars.json -out=lab.tfplan
terraform show lab.tfplan
```

Choose a unique prefix and ensure the resource group does not already exist. Use `az group exists --name ens-lab-rg` (adjust prefix); stop if true. The default uses Azure-managed zone placement; set `zones` only after verifying region support. Review all resource creations, SKU costs and the absence of VM public IPs. `enable_dnat` must remain false initially. AzureRM may register resource providers during initialization/planning depending on permissions and provider configuration. Terraform lock file may be committed after review; state and saved plans must remain private. For team usage migrate to a separately provisioned Azure Storage backend with Entra authentication, RBAC, private networking, versioning and locking.

## 3. Deploy

```bash
terraform apply lab.tfplan
terraform output
```

Allow time for Firewall and Bastion provisioning. If apply fails, inspect the error and state, correct the configuration, and create a fresh plan. Never delete the state to bypass a failure. Verify all four peerings are Connected. DNS for the spokes is assigned to the firewall's actual private IP. No hard-coded firewall IP is used. Gateway transit is disabled because no gateway is deployed.

## 4. Verify control-plane configuration

From the repository root:

```bash
bash scripts/inventory.sh
```

Review private `reports/live/` files. For each VM NIC, verify the active default route and opposite-spoke route have next hop VirtualAppliance and the actual firewall IP. Production web/app/db cross-tier routes use the destination subnet /24. The hub peering route remains direct for Bastion. Check effective NSGs, public IP inventory, peering state, firewall policy and diagnostic categories. Only Firewall and Bastion should own public IPs. Azure platform traffic and same-subnet traffic are not forced through the firewall.

## 5. Connect through Bastion and configure the web workload

In `terraform/`, retrieve the IDs and names:

```bash
RG=$(terraform output -raw resource_group)
BASTION=$(terraform output -raw bastion_name)
WEB_ID=$(terraform output -json vm_ids | python3 -c 'import json,sys; print(json.load(sys.stdin)["prod-web"])')
az network bastion ssh --name "$BASTION" --resource-group "$RG" \
  --target-resource-id "$WEB_ID" --auth-type ssh-key \
  --username labadmin --ssh-key ~/.ssh/ens-lab
```

If CLI requests the Bastion extension, install it using `az extension add --name bastion` or use the portal Bastion SSH client. The SSH session must use the private key; do not paste it into a public service. On the web VM, copy the commands in `scripts/setup-web.sh` into a shell script and execute with sudo. It installs Nginx from Ubuntu repositories and serves a static non-sensitive marker. If apt fails, inspect DNS and firewall logs; add only the actual required trusted mirror FQDN, not a broad Internet allow rule. Ubuntu was selected for predictable package management; the original guide used Rocky Linux and Windows examples.

On the web VM, verify `curl -fsS http://127.0.0.1/` returns `Azure Enterprise Network Security`. This is a positive service baseline before negative tests.

## 6. Test egress and segmentation

Connect to the development VM with the same Bastion command, substituting `dev-probe` in the JSON lookup. Install curl if missing (`sudo apt-get update && sudo apt-get install -y curl`). Run `scripts/guest-check.sh` (copy its content into the VM). It checks HTTPS to example.com, expects no successful connection to example.org and expects no successful HTTP connection to the production private IP. No packet flooding or third-party scanning is performed. A failed connection or HTTP 403/470 response alone does not establish the blocking control: confirm DNS resolution, active routes, positive service baseline and matching firewall deny logs. If the guest check fails, diagnose rather than weaken policy.

## 7. Optional DNAT demonstration

Only after the web VM is healthy, edit the private variable file: set `enable_dnat` to true and `dnat_source_cidrs` to a list of approved public IPv4 /32 client addresses. Never use `0.0.0.0/0` or a wildcard. Create and review a fresh plan and apply it. The NSG permits web traffic from the firewall subnet and approved client addresses only; it does not open SSH to the internet. Azure Firewall performs inbound translation and policy enforcement. Test from the approved client:

```bash
FW_PUBLIC_IP=$(terraform output -raw firewall_public_ip)
curl --connect-timeout 10 --max-time 20 -fsS "http://$FW_PUBLIC_IP/"
```

Expect the marker. Test from a second controlled, non-approved network; expect no successful HTTP response. Verify AZFWNatRule and network logs. HTTP is intentionally a non-sensitive lab demonstration; no credentials, login or confidential data. Disable DNAT again and re-plan/apply. For production web traffic use TLS termination, WAF and appropriate application architecture.

## 8. Monitor and investigate

Use Log Analytics workspace Logs with the files in `kql/`. Wait for ingestion, check table existence and timestamps. Use a known test window. The structured diagnostic categories must be available in the target region/API. If a category is unsupported, inspect `az monitor diagnostic-settings categories list --resource <firewall-id>` and adjust only after review. Verify actual deny events, allowed FQDN, DNAT events when enabled, and IDPS mode. Do not generate malicious traffic just to trigger IDPS. Absence of an IDPS event is not proof of prevention.

## 9. TLS inspection and other extensions

Premium supports TLS inspection, but it is not enabled in this baseline. In an isolated extension lab, create a dedicated issuing CA, import a supported certificate with private key into Key Vault, assign a managed identity to the firewall policy with the required certificate/secret permissions, configure the TLS certificate and enable TLS termination on selected application rules. Distribute the CA trust to authorized test clients. Validate certificate chain, expiry, rotation, privacy exclusions and applications that use certificate pinning. Do not commit the CA private key or weaken client certificate validation. Follow current Microsoft guidance in SECURITY.md. VPN/ExpressRoute gateway transit, private endpoints and Windows workloads require separate designs and validation.

## 10. Teardown

From `terraform/`, review a destroy plan:

```bash
terraform plan -destroy -var-file=lab.tfvars.json -out=destroy.tfplan
terraform show destroy.tfplan
terraform apply destroy.tfplan
```

Confirm the lab resource group is gone (`az group exists --name <lab-rg>` returns false). Check subscription inventory and cost reports for leftovers. Keep private evidence only as required; remove local saved plans and state securely after confirming teardown. Do not run resource-group deletion against a shared group.
