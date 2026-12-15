# Security design and limitations

| Control | Design | Verification |
|---|---|---|
| Network isolation | Hub-only peering, explicit cross-spoke UDRs and deny rules | Effective routes and deny logs |
| Intra-spoke segmentation | Other tier /24 routes plus subnet NSGs | Route inspection; future workload tests |
| Private access | No public workload IP, SSH key only, Bastion subnet source | NIC inventory and successful Bastion SSH |
| Egress | Firewall DNS proxy and limited HTTP/S FQDN allowlist | Guest tests plus application logs |
| Ingress | DNAT disabled by default, approved /32 only when enabled | Approved and unapproved client tests |
| Detection | Threat intelligence Deny; Premium IDPS Alert by default | Policy inspection and telemetry |
| Logs | Dedicated firewall tables, 30-day workspace retention | Diagnostic settings and KQL |
| Change control | Review plans, offline tests and CI validation | Pull request and plan review |

Network rule evaluation precedes application rules; no blanket network deny-all is configured. Azure Firewall has default-deny behavior with built-in infrastructure exceptions. Explicit cross-spoke deny rules are intentional. Longest prefix match takes precedence before route source preference; explicit destination routes avoid relying solely on 0/0. Same-subnet flows, Azure platform traffic (including platform endpoints) and direct hub management flows are not inspected by this routing design. No claim of comprehensive DNS exfiltration prevention: DNS proxy configuration is not a complete DNS security policy. NSGs and firewall rules are stateful. NSGs permit Bastion SSH, and optional DNAT web access only; outbound NSG defaults rely on the UDR/firewall design. A separate production policy should constrain platform exceptions, DNS, management and egress further.

IDPS Alert is detection only; switching to Deny requires staged tuning and review. TLS inspection, CA lifecycle, WAF, VPN/ER, DDoS plan, Azure Policy, private endpoints, multi-region failover and centralized identity governance are extensions, not deployed. A reserved gateway subnet is not a gateway. The example uses a single resource group and region, not a multi-subscription landing zone. For production use separate ownership/RBAC, policy guardrails, remote state, approved provider lock, regional resilience and cost monitoring. No credentials or customer identifiers are stored here. Report security issues privately to the repository owner; do not post live state or logs.

## References

- [Azure Firewall rule processing](https://learn.microsoft.com/en-us/azure/firewall/rule-processing)
- [Azure Firewall design guide](https://learn.microsoft.com/en-us/azure/networking/design-guide/azure-firewall)
- [Azure Firewall Premium features](https://learn.microsoft.com/en-us/azure/firewall/premium-features)
- [Azure Firewall Premium certificates](https://learn.microsoft.com/en-us/azure/firewall/premium-certificates)
- [Azure virtual network routing](https://learn.microsoft.com/en-us/azure/virtual-network/virtual-networks-udr-overview)
- [Azure Bastion](https://learn.microsoft.com/en-us/azure/bastion/bastion-overview)
