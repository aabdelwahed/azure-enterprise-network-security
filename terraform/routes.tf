resource "azurerm_route_table" "workload" {
  for_each                      = local.subnets
  name                          = "${var.prefix}-rt-${each.key}"
  resource_group_name           = azurerm_resource_group.lab.name
  location                      = var.location
  tags                          = local.tags
  bgp_route_propagation_enabled = false

  route {
    name                   = "default-inspection"
    address_prefix         = "0.0.0.0/0"
    next_hop_type          = "VirtualAppliance"
    next_hop_in_ip_address = azurerm_firewall.hub.ip_configuration[0].private_ip_address
  }
  route {
    name                   = "other-spoke"
    address_prefix         = each.value.spoke == "prod" ? local.spokes.dev : local.spokes.prod
    next_hop_type          = "VirtualAppliance"
    next_hop_in_ip_address = azurerm_firewall.hub.ip_configuration[0].private_ip_address
  }
  dynamic "route" {
    for_each = { for k, v in local.subnets : k => v if v.spoke == each.value.spoke && k != each.key }
    content {
      name                   = "inspect-${route.key}"
      address_prefix         = route.value.cidr
      next_hop_type          = "VirtualAppliance"
      next_hop_in_ip_address = azurerm_firewall.hub.ip_configuration[0].private_ip_address
    }
  }
}
