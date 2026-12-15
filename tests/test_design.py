"""Offline regression checks; these are not Azure provider or connectivity tests."""
import ipaddress
import json
import pathlib
import subprocess
import tempfile
import os
import unittest
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[1]
TF = ROOT / 'terraform'
FILES = {p.name: json.loads(p.read_text()) for p in TF.glob('*.json')}
RES = {}
for data in FILES.values():
    for kind, entries in data.get('resource', {}).items():
        RES.setdefault(kind, {}).update(entries)
LOC = FILES['variables.tf.json']['locals']
VAR = FILES['variables.tf.json']['variable']

def res(kind, name):
    return RES['azurerm_' + kind][name]

class DesignTests(unittest.TestCase):
    def test_nonoverlapping_vnets(self):
        nets = [ipaddress.ip_network(c) for c in [LOC['hub_cidr'], *LOC['spokes'].values()]]
        for i, net in enumerate(nets):
            for other in nets[i+1:]:
                self.assertFalse(net.overlaps(other))

    def test_workload_subnet_containment(self):
        nets = []
        for sub in LOC['subnets'].values():
            net = ipaddress.ip_network(sub['cidr'])
            self.assertTrue(net.subnet_of(ipaddress.ip_network(LOC['spokes'][sub['spoke']])))
            self.assertFalse(any(net.overlaps(n) for n in nets))
            nets.append(net)

    def test_reserved_subnets(self):
        for key, name in [('firewall','AzureFirewallSubnet'), ('bastion','AzureBastionSubnet'), ('gateway','GatewaySubnet')]:
            self.assertEqual(res('subnet',key)['name'], name)
        for key in ['firewall_subnet','bastion_subnet']:
            self.assertLessEqual(ipaddress.ip_network(LOC[key]).prefixlen, 26)

    def test_static_vm_addresses(self):
        ips = set()
        for vm in LOC['workloads'].values():
            ip = ipaddress.ip_address(vm['ip'])
            net = ipaddress.ip_network(LOC['subnets'][vm['subnet']]['cidr'])
            self.assertIn(ip, net)
            self.assertGreaterEqual(int(ip)-int(net.network_address), 4)
            self.assertNotEqual(ip, net.broadcast_address)
            self.assertNotIn(ip, ips)
            ips.add(ip)

    def test_only_hub_public_ips(self):
        self.assertEqual(set(RES['azurerm_public_ip']), {'firewall','bastion'})
        self.assertNotIn('public_ip_address_id', res('network_interface','workload')['ip_configuration'])
        self.assertFalse(res('subnet','workload')['default_outbound_access_enabled'])

    def test_ssh_key_only(self):
        vm = res('linux_virtual_machine','workload')
        self.assertTrue(vm['disable_password_authentication'])
        self.assertNotIn('admin_password', vm)
        self.assertIn('ssh_public_key_path', vm['admin_ssh_key']['public_key'])

    def test_bidirectional_peering(self):
        peers = RES['azurerm_virtual_network_peering']
        self.assertEqual(set(peers), {'hub_to_spoke','spoke_to_hub'})
        for peer in peers.values():
            self.assertTrue(peer['allow_forwarded_traffic'])
            self.assertFalse(peer['use_remote_gateways'])
            self.assertFalse(peer['allow_gateway_transit'])

    def test_firewall_premium_and_dns(self):
        policy = res('firewall_policy','hub')
        self.assertEqual(policy['sku'],'Premium')
        self.assertTrue(policy['dns']['proxy_enabled'])
        self.assertEqual(policy['threat_intelligence_mode'],'Deny')
        self.assertEqual(VAR['idps_mode']['default'],'Alert')
        self.assertIn('private_ip_address', res('virtual_network','spoke')['dns_servers'][0])

    def test_routes_explicit(self):
        routes = (TF/'routes.tf').read_text()
        for marker in ['0.0.0.0/0','local.spokes.dev : local.spokes.prod','v.spoke == each.value.spoke && k != each.key','route.value.cidr','azurerm_firewall.hub.ip_configuration[0].private_ip_address']:
            self.assertIn(marker,routes)
        self.assertEqual(routes.count('"VirtualAppliance"'),3)
        self.assertEqual(res('subnet_route_table_association','workload')['for_each'],'${local.subnets}')

    def test_cross_spoke_deny(self):
        col = res('firewall_policy_rule_collection_group','segmentation')['network_rule_collection'][0]
        self.assertEqual(col['action'],'Deny')
        self.assertEqual({(r['source_addresses'][0],r['destination_addresses'][0]) for r in col['rule']},{('10.1.0.0/16','10.2.0.0/16'),('10.2.0.0/16','10.1.0.0/16')})

    def test_no_wildcard_egress(self):
        rule = res('firewall_policy_rule_collection_group','egress')['application_rule_collection'][0]['rule'][0]
        self.assertNotIn('*', ''.join(rule['destination_fqdns']))
        self.assertIn('example.com',rule['destination_fqdns'])
        self.assertNotIn('example.org',rule['destination_fqdns'])

    def test_dnat_opt_in(self):
        self.assertFalse(VAR['enable_dnat']['default'])
        self.assertEqual(VAR['dnat_source_cidrs']['default'],[])
        self.assertIn('endswith(c, "/32")',VAR['dnat_source_cidrs']['validation']['condition'])
        dnat = res('firewall_policy_rule_collection_group','dnat')
        self.assertIn('var.enable_dnat',dnat['count'])
        self.assertIn('length(var.dnat_source_cidrs) > 0',dnat['lifecycle']['precondition']['condition'])
        rule = dnat['nat_rule_collection'][0]['rule'][0]
        self.assertEqual(rule['translated_address'],LOC['workloads']['prod-web']['ip'])
        self.assertEqual(rule['destination_ports'],['80'])
        self.assertEqual(rule['source_addresses'],'${var.dnat_source_cidrs}')

    def test_nsg_restrictions(self):
        rules = RES['azurerm_network_security_rule']
        self.assertEqual(rules['bastion']['source_address_prefixes'],['${local.bastion_subnet}'])
        self.assertEqual(rules['bastion']['destination_port_ranges'],['22'])
        self.assertEqual(rules['deny_inbound']['access'],'Deny')
        self.assertIn('var.enable_dnat',rules['web']['for_each'])
        self.assertEqual(rules['web']['destination_port_ranges'],['80'])

    def test_structured_logging(self):
        diag = res('monitor_diagnostic_setting','firewall')
        self.assertEqual(diag['log_analytics_destination_type'],'Dedicated')
        categories = {v['category'] for v in diag['enabled_log']}
        for query in (ROOT/'kql').glob('*.kql'):
            self.assertIn(query.read_text().splitlines()[0],categories)

    def test_private_inputs_ignored(self):
        ignore = (ROOT/'.gitignore').read_text()
        for pattern in ['*.tfstate','*.tfvars.json','*.tfplan','*.key','reports/','*.pdf']:
            self.assertIn(pattern,ignore)
        self.assertEqual(FILES['lab.tfvars.example.json']['subscription_id'],'00000000-0000-0000-0000-000000000000')

    def test_no_pdf_or_personal_material(self):
        self.assertFalse(list(ROOT.rglob('*.pdf')))
        self.assertFalse(list(ROOT.rglob('PUBLISH.md')))
        self.assertIn('https://abdelwahed.me/1409-2/',(ROOT/'README.md').read_text())

    def test_svg_valid(self):
        ET.parse(ROOT/'architecture/hub-spoke.svg')

    def test_shell_syntax(self):
        for script in (ROOT/'scripts').glob('*.sh'):
            subprocess.run(['bash','-n',str(script)],check=True)

    def test_ci_no_apply(self):
        ci = (ROOT/'.github/workflows/validate.yml').read_text()
        self.assertIn('terraform -chdir=terraform validate',ci)
        self.assertNotIn('terraform apply',ci)
        self.assertIn('contents: read',ci)

    def mock_guest(self, denied_status):
        with tempfile.TemporaryDirectory() as tmp:
            path=pathlib.Path(tmp)
            (path/'getent').write_text('#!/bin/sh\nexit 0\n')
            (path/'curl').write_text('#!/bin/sh\ncase "$*" in *example.com*) exit 0;; *example.org*) printf "'+denied_status+'"; exit 0;; *) exit 7;; esac\n')
            for f in path.iterdir(): f.chmod(0o755)
            return subprocess.run(['bash',str(ROOT/'scripts/guest-check.sh')],env=dict(os.environ,PATH=tmp+':'+os.environ['PATH']),capture_output=True,text=True)

    def test_guest_mock_expected_denial(self):
        result=self.mock_guest('470')
        self.assertEqual(result.returncode,0,result.stdout)
        self.assertIn('correlate with firewall',result.stdout)

    def test_guest_mock_unexpected_allow(self):
        result=self.mock_guest('200')
        self.assertNotEqual(result.returncode,0)
        self.assertIn('REVIEW',result.stdout)

if __name__ == '__main__': unittest.main()
