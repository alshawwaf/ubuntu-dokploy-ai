"""The re-run guard of install.sh. Run with: python3 -m unittest discover -s tests"""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

INSTALL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "install.sh")
BASH = shutil.which("bash")


def function(name):
    with open(INSTALL, encoding="utf-8") as fh:
        return re.search(rf"^{name}\(\) \{{\n.*?^\}}\n", fh.read(), re.S | re.M).group(0)


def run(script, cwd):
    # As a file: a long multi-line argument does not survive every platform.
    with open(os.path.join(cwd, "case.sh"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("set -Eeuo pipefail\n" + script)
    return subprocess.run([BASH, "case.sh"], cwd=cwd, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, encoding="utf-8")


@unittest.skipUnless(BASH, "bash is not installed")
class ExistingAppsTest(unittest.TestCase):
    def apps(self, *folders):
        with tempfile.TemporaryDirectory() as root:
            for folder in folders:
                os.makedirs(os.path.join(root, folder))
            result = run(function("existing_apps") + "existing_apps dokploy\n", root)
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout.split()

    def test_fresh_host(self):
        self.assertEqual(self.apps(), [])

    def test_install_that_stopped_before_the_first_app(self):
        self.assertEqual(self.apps("dokploy/compose", "dokploy/applications", "dokploy/traefik"), [])

    def test_deployed_apps(self):
        self.assertEqual(self.apps("dokploy/compose/hub-ab12", "dokploy/applications/site-cd34"),
                         ["hub-ab12", "site-cd34"])


@unittest.skipUnless(BASH, "bash is not installed")
class ConfirmWipeTest(unittest.TestCase):
    def confirm(self, answer=None, yes=0, domain="example.com"):
        """answer=None: no terminal. Otherwise a file takes the place of /dev/tty."""
        with tempfile.TemporaryDirectory() as root:
            if answer is not None:
                with open(os.path.join(root, "tty"), "w", newline="\n") as fh:
                    fh.write(answer)
            script = (f"CLEAN=''; DOMAIN='{domain}'; YES_DELETE_DATA={yes}; INSTALL_DIR=/opt/x\n"
                      'die() { echo "$*" >&2; exit 1; }\n'
                      + function("confirm_wipe").replace("/dev/tty", "./tty")
                      + "confirm_wipe hub-ab12\necho confirmed\n")
            return "confirmed" in run(script, root).stdout

    def test_terminal(self):
        self.assertTrue(self.confirm("example.com\n"))
        self.assertFalse(self.confirm("yes\n"))
        self.assertFalse(self.confirm("\n"))
        self.assertFalse(self.confirm(""))

    def test_terminal_still_asks_with_the_second_flag(self):
        self.assertFalse(self.confirm("no\n", yes=1))

    def test_no_terminal(self):
        self.assertFalse(self.confirm())
        self.assertTrue(self.confirm(yes=1))

    def test_no_domain(self):
        self.assertFalse(self.confirm(yes=1, domain=""))


if __name__ == "__main__":
    unittest.main()
