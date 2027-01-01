"""Run with: python3 -m unittest discover -s tests"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "automation"))
import firewall_rules as fw

OLD_INSTALLER_FILE = """#
*filter
:ufw-after-input - [0:0]
-A ufw-after-input -p udp --dport 137 -j ufw-skip-to-policy-input

:DOCKER-USER - [0:0]
-A DOCKER-USER -m conntrack --ctstate RELATED,ESTABLISHED -j RETURN
-A DOCKER-USER -i eth0 -p tcp --dport 80 -j RETURN
-A DOCKER-USER -i eth0 -p tcp --dport 443 -j RETURN
-A DOCKER-USER -i eth0 -j DROP

COMMIT
"""


class ChainTest(unittest.TestCase):
    def test_established_first_and_drop_last(self):
        rules = [l for l in fw.docker_user_lines("eth0") if l.startswith("-A")]
        self.assertIn("RELATED,ESTABLISHED", rules[0])
        self.assertEqual(rules[-1], "-A DOCKER-USER -i eth0 -j DROP")

    def test_matches_the_published_port_not_the_container_port(self):
        text = "\n".join(fw.docker_user_lines("eth0"))
        self.assertIn("-p tcp -m conntrack --ctorigdstport 80 -j RETURN", text)
        self.assertIn("-p tcp -m conntrack --ctorigdstport 443 -j RETURN", text)
        self.assertNotIn("--dport", text)

    def test_bad_interface_is_refused(self):
        for iface in ("", "eth0 -j ACCEPT", None):
            with self.assertRaises(ValueError):
                fw.docker_user_lines(iface)


class HostPortsTest(unittest.TestCase):
    ports = [("A", 5514, "udp"), ("A", 5514, "tcp"), ("B", 5514, "udp")]

    def test_one_rule_per_port_and_network_before_the_drop(self):
        lines = fw.docker_user_lines("eth0", self.ports, ["192.0.2.0/24", "198.51.100.0/24"])
        rules = [l for l in lines if "5514" in l]
        self.assertEqual(len(rules), 4)
        self.assertEqual(len(set(rules)), 4)
        self.assertIn("-A DOCKER-USER -i eth0 -s 192.0.2.0/24 -p udp "
                      "-m conntrack --ctorigdstport 5514 -j RETURN", rules)
        self.assertTrue(lines[-1].endswith("-j DROP"))

    def test_no_network_means_closed(self):
        self.assertEqual(fw.docker_user_lines("eth0", self.ports, []), fw.docker_user_lines("eth0"))
        self.assertIn("closed", fw.summary(self.ports, [])[0])

    def test_removing_a_network_removes_its_rules(self):
        opened = fw.docker_user_lines("eth0", self.ports, ["192.0.2.0/24"])
        text, _ = fw.merge_after_rules("", opened)
        text, gone = fw.merge_after_rules(text, fw.docker_user_lines("eth0", self.ports, []))
        self.assertNotIn("5514", text)
        self.assertEqual(len(gone), 2)

    def test_cidrs(self):
        self.assertEqual(fw.parse_cidrs("192.0.2.9/24, 198.51.100.7,192.0.2.0/24"),
                         ["192.0.2.0/24", "198.51.100.7/32"])
        self.assertEqual(fw.parse_cidrs(""), [])
        for bad in ("lab", "2001:db8::/32", "192.0.2.0/33"):
            with self.assertRaises(ValueError):
                fw.parse_cidrs(bad)

    def test_bad_config_entries(self):
        for entry in ({"port": "5514"}, {"port": 0}, {"port": 5514, "proto": "icmp"}, {"proto": "udp"}):
            with self.assertRaises(ValueError):
                fw.host_ports([{"name": "A", "host_ports": [entry]}])

    def test_shipped_config(self):
        path = os.path.join(os.path.dirname(fw.__file__), "dokploy_config.json")
        with open(path, encoding="utf-8") as fh:
            ports = fw.host_ports(json.load(fh))
        self.assertEqual(ports, [("Drawbridge", 5514, "udp"), ("Drawbridge", 5514, "tcp")])


class MergeTest(unittest.TestCase):
    chain = fw.docker_user_lines("eth0")

    def test_replaces_old_rules_and_keeps_the_rest(self):
        text, gone = fw.merge_after_rules(OLD_INSTALLER_FILE, self.chain)
        self.assertEqual(text.count(":DOCKER-USER"), 1)
        self.assertNotIn("-A DOCKER-USER -i eth0 -p tcp --dport", text)
        self.assertIn("--dport 137", text)
        self.assertEqual(len(gone), 2)
        self.assertLess(text.index("-j DROP"), text.index("COMMIT"))

    def test_second_run_changes_nothing(self):
        for start in (OLD_INSTALLER_FILE, "", fw._TEMPLATE):
            once, _ = fw.merge_after_rules(start, self.chain)
            twice, gone = fw.merge_after_rules(once, self.chain)
            self.assertEqual(once, twice)
            self.assertEqual(gone, [])

    def test_other_tables_stay(self):
        nat = "*nat\n:POSTROUTING ACCEPT [0:0]\nCOMMIT\n"
        text, _ = fw.merge_after_rules(nat + fw._TEMPLATE, self.chain)
        self.assertTrue(text.startswith(nat))

    def test_update_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "after.rules")
            self.assertTrue(fw.update_file(path, self.chain)[0])
            self.assertFalse(fw.update_file(path, self.chain)[0])


if __name__ == "__main__":
    unittest.main()
