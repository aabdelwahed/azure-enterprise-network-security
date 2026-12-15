# Traffic flow matrix

| Source | Destination | Intended result | Enforcement |
|---|---|---|---|
| Admin | Bastion | Allowed through Azure Bastion service | Azure RBAC and SSH key |
| Bastion subnet | Workload TCP 22 | Allow | Direct peering, NSG |
| Dev workload | Prod web TCP 80 | Deny | UDR, firewall explicit deny, NSG |
| Prod workload | Dev workload | Deny | UDR, firewall explicit deny, NSG |
| Prod web | Prod app/db | Deny unless future explicit rules | /24 UDR and NSG |
| Workloads | Firewall DNS proxy | Allow | VNet DNS configuration |
| Workloads | Approved HTTP/S FQDN | Allow | Firewall application rule |
| Workloads | Other Internet HTTP/S | Deny except platform exceptions | Firewall policy |
| Approved client | Firewall public TCP 80 | Optional allow | DNAT, NSG |
| Unapproved client | Firewall public TCP 80 | Deny | No matching DNAT |

Hub 10.0.0.0/16: gateway 10.0.0.0/27, firewall 10.0.1.0/26, Bastion 10.0.2.0/26. Prod 10.1.0.0/16: web 10.1.1.0/24, app 10.1.2.0/24, db 10.1.3.0/24. Dev 10.2.0.0/16: web 10.2.1.0/24. Web VM 10.1.1.10, probe 10.2.1.10. These are lab addresses, not evidence from a real deployment.
