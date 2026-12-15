# Azure Enterprise Network Security

A Terraform-based Azure hub-and-spoke security lab with centralized Azure Firewall Premium inspection, isolated production and development workloads, private Bastion access and structured security telemetry.

**Release:** 1.0.0 | **Status:** offline design and configuration checks; live Azure deployment pending.

## Architecture

![Hub and spoke security architecture](architecture/hub-spoke.svg)

| Component | Implementation |
|---|---|
| Hub | 10.0.0.0/16, Firewall Premium, Bastion Standard, reserved GatewaySubnet |
| Production | 10.1.0.0/16, web VM, reserved app and database subnets |
| Development | 10.2.0.0/16, private connectivity probe VM |
| Inspection | Per-subnet UDRs, DNS proxy, FQDN allowlist, explicit cross-spoke deny |
| Workload access | SSH keys, no VM public IP, NSGs allowing Bastion SSH only by default |
| Inbound publishing | Optional source-restricted HTTP DNAT; disabled by default |
| Telemetry | Resource-specific Azure Firewall logs in Log Analytics |

## Start here

1. Read [deployment and validation](docs/LAB-GUIDE.md) and [security design](docs/SECURITY.md).
2. Review costs and select a dedicated lab subscription. Firewall Premium and Bastion incur hourly charges even without traffic.
3. Run `python3 -m unittest discover -s tests -v` from the repository root.
4. Configure private inputs using `terraform/lab.tfvars.example.json`, then run Terraform init, validate and plan as described in the guide.
5. Apply only after reviewing the plan. Collect live validation evidence and destroy the lab when finished.

## Repository layout

- `terraform/`: native Terraform JSON and HCL configuration; no credentials or state.
- `scripts/`: preflight, read-only inventory, guest setup and connectivity checks.
- `kql/`: firewall hunting and troubleshooting queries.
- `architecture/`: diagram and traffic flow matrix.
- `docs/`: implementation, security, validation and modernization notes.
- `tests/`: offline design regression checks; GitHub Actions also runs Terraform validation.

## Original technical publication

Based on Ahmed Abdelwahed's [Azure Hub-Spoke Network Topology — Technical Guide](https://abdelwahed.me/1409-2/), March 2026. The original guide describes the CLI-first foundation and security lab. This repository extends that design with a new Terraform implementation and validation workflow. Original screenshots and PDF files are not included. The new implementation has not yet been validated in a live subscription.

## Scope

Single-region lab, not a production landing zone. TLS inspection, VPN/ExpressRoute, private endpoints, WAF, multi-region resilience and Windows workloads are documented extensions, not deployed features. No claim is made that every packet traverses the firewall: same-subnet traffic, Azure platform traffic and direct Bastion management paths are exceptions.
