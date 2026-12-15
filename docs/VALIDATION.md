# Validation status

## Offline checks

Run `python3 -m unittest discover -s tests -v`. The initial release passed 21 offline regression checks (including two mocked guest connectivity outcomes). JSON parsing, shell syntax and SVG XML parsing also passed. These inspect the actual Terraform JSON/HCL files, IP ranges, exposure controls, route expressions, workflow and documentation. They do not evaluate the AzureRM provider schema or Azure behavior. GitHub Actions is configured to run Terraform init (without backend), fmt and validate; no cloud credentials or apply steps are used. A successful workflow is required before live deployment.

## Live acceptance matrix (not yet executed)

| ID | Test | Expected evidence | Status |
|---|---|---|---|
| NET-01 | Four peerings | Connected in both directions | Pending |
| NET-02 | Effective route inspection | Firewall next hop for default, other spoke and other prod tiers | Pending |
| NET-03 | Public IP inventory | Firewall and Bastion only | Pending |
| SEC-01 | Bastion SSH | Both private VMs reachable | Pending |
| SEC-02 | Web service baseline | Local HTTP marker | Pending |
| SEC-03 | Approved egress | example.com HTTPS and matching allow log | Pending |
| SEC-04 | Unapproved egress | example.org denied with matching log | Pending |
| SEC-05 | Dev to prod | Failed connection plus explicit deny log | Pending |
| SEC-06 | DNAT disabled | No public web service | Pending |
| SEC-07 | Optional DNAT | Approved client succeeds, other controlled client fails | Pending |
| SOC-01 | Log ingestion | Structured logs and timestamps | Pending |
| SOC-02 | IDPS configuration | Alert or reviewed Deny mode, no fabricated events | Pending |
| OPS-01 | Destroy | Lab resource group gone, cost review | Pending |

Record UTC time, test ID, expected/actual outcome, sanitized evidence and reviewer. Store raw evidence in ignored reports/ only. Do not publish tenant/subscription IDs, actual IPs, logs or resource identifiers. Negative connectivity alone is not sufficient evidence of firewall enforcement. Live tests and Terraform provider validation have not been run in the creation environment.
