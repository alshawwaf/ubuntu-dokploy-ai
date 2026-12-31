"""Run with: python3 -m unittest discover -s tests"""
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
