"""The re-run guard and the file modes of install.sh. Run with: python3 -m unittest discover -s tests"""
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


@unittest.skipUnless(BASH, "bash is not installed")
class ConfirmUninstallTest(unittest.TestCase):
    def confirm(self, answer=None, yes=0):
        """answer=None: no terminal. Otherwise a file takes the place of /dev/tty.
        Returns (confirmed, what the operator sees)."""
        with tempfile.TemporaryDirectory() as root:
            if answer is not None:
                with open(os.path.join(root, "tty"), "w", newline="\n") as fh:
                    fh.write(answer)
            script = (f"ASSUME_YES={yes}\n"
                      'die() { echo "$*" >&2; exit 1; }\n'
                      + function("confirm_uninstall").replace("/dev/tty", "./tty")
                      + "confirm_uninstall 'containers: 40   volumes: 30'\necho confirmed\n")
            result = run(script, root)
            return "confirmed" in result.stdout, result.stderr

    def test_terminal(self):
        self.assertTrue(self.confirm("yes\n")[0])
        self.assertFalse(self.confirm("y\n")[0])
        self.assertFalse(self.confirm("\n")[0])
        self.assertFalse(self.confirm("")[0])

    def test_the_question_names_what_goes(self):
        seen = self.confirm("no\n")[1]
        self.assertIn("containers: 40", seen)
        self.assertIn('Type "yes"', seen)
        self.assertIn("Nothing was removed", seen)

    def test_no_terminal(self):
        self.assertFalse(self.confirm()[0])
        self.assertTrue(self.confirm(yes=1)[0])

    def test_yes_on_the_command_line_asks_nothing(self):
        confirmed, seen = self.confirm("no\n", yes=1)
        self.assertTrue(confirmed)
        self.assertEqual(seen, "")

    def test_it_is_asked_before_the_display_starts(self):
        with open(INSTALL, encoding="utf-8") as fh:
            body = function("run_uninstall")
        self.assertLess(body.index("confirm_uninstall "), body.index("ui_begin "))
        self.assertNotIn("read -r _reply", body)


@unittest.skipUnless(BASH and os.name == "posix", "needs POSIX file modes")
class PermissionsTest(unittest.TestCase):
    def test_modes(self):
        with tempfile.TemporaryDirectory() as root:
            code = os.path.join(root, "dokploy", "compose", "hub-ab12", "code")
            os.makedirs(os.path.join(code, "backend"))
            files = {".env": 0o600, "docker-compose.yml": 0o644, "backend/.env": 0o644}
            for name in files:
                path = os.path.join(code, name)
                open(path, "w").close()
                os.chmod(path, 0o644)
            os.chmod(os.path.join(root, "dokploy"), 0o777)
            result = run(function("tighten_dokploy_permissions")
                         + "tighten_dokploy_permissions dokploy\n", root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(os.stat(os.path.join(root, "dokploy")).st_mode & 0o777, 0o755)
            for name, mode in files.items():
                self.assertEqual(os.stat(os.path.join(code, name)).st_mode & 0o777, mode, name)


if __name__ == "__main__":
    unittest.main()
