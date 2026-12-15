# Original guide and implementation changes

The March 2026 technical guide (15 pages) is the source for the architecture. It documents IP planning, CLI VNet creation, bidirectional peering, Firewall Premium, UDRs, Bastion, and Nginx DNAT. It also describes optional shared services and TLS inspection capabilities. The new code is a separate implementation, not a recovered copy of original deployment files.

| Source phase | New implementation |
|---|---|
| 1 Address plan | Fixed non-overlapping RFC1918 lab CIDRs, tests for overlap and reserved subnets |
| 2 VNet deployment | Terraform hub, prod and dev, reserved gateway subnet |
| 3 Peering | Both directions, forwarded traffic allowed, gateway transit disabled until gateway exists |
| 4 Firewall | Premium policy, DNS proxy, explicit cross-spoke deny, narrow application allowlist, IDPS Alert |
| 5 UDR | Default route plus explicit destination spoke and cross-tier prefixes; dynamic firewall IP |
| 6 Bastion | Private Ubuntu workloads, SSH keys, NSGs; Windows/Rocky alternatives are not automated |
| 7 DNAT | Nginx marker, opt-in restricted source addresses, NSG defense in depth |

Added: structured logging, KQL, offline tests, CI, private evidence workflow, plan review and teardown. Original PDF is referenced by the blog only. Corrected route and firewall evaluation assumptions; no universal inspection or production-readiness claim. TLS inspection is a documented extension, not an enabled feature.
