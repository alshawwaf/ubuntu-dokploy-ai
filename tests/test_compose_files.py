"""The compose files the installer sends to Dokploy itself. Run with: python3 -m unittest discover -s tests"""
import json
import os
import re
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as fh:
        return fh.read()


def code(text):
    """The file without comment lines."""
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))


APPS = json.loads(read("automation/dokploy_config.json"))
LOCAL = {app["name"]: app["localCompose"] for app in APPS if app.get("localCompose")}


class LocalComposeTest(unittest.TestCase):
    def test_every_named_file_exists(self):
        self.assertTrue(LOCAL)
        for name, path in LOCAL.items():
            self.assertTrue(os.path.isfile(os.path.join(ROOT, path)), f"{name}: {path}")

    def test_none_builds(self):
        # A local compose file reaches Dokploy as a raw source: there is no clone to build from.
        for name, path in LOCAL.items():
            self.assertNotRegex(code(read(path)), r"(?m)^\s+build:", name)

    def test_every_image_is_pulled_again_on_a_deploy(self):
        for name, path in LOCAL.items():
            text = code(read(path))
            images = len(re.findall(r"(?m)^\s+image:", text))
            self.assertGreater(images, 0, name)
            self.assertEqual(images, len(re.findall(r"(?m)^\s+pull_policy: always\s*$", text)), name)

    def test_the_service_of_the_domain_is_in_the_file(self):
        for app in APPS:
            if app.get("localCompose"):
                self.assertRegex(code(read(app["localCompose"])), rf"(?m)^  {re.escape(app['service'])}:\s*$", app["name"])


class HostPortsTest(unittest.TestCase):
    """A port the firewall can open for the lab must be published by the app."""

    def test_every_host_port_is_published(self):
        checked = 0
        for app in APPS:
            for entry in app.get("host_ports", []):
                self.assertIn("localCompose", app, f"{app['name']}: the repository's file publishes no port")
                text = code(read(app["localCompose"]))
                # ${NAME:-5514} stands for its default.
                flat = re.sub(r"\$\{[A-Z_]+:-(\d+)\}", r"\1", text)
                self.assertIn(f'"{entry["port"]}:{entry["port"]}/{entry["proto"]}"', flat, app["name"])
                checked += 1
        self.assertGreater(checked, 0)

    def test_drawbridge_keeps_the_volume_of_its_repository_file(self):
        text = code(read(LOCAL["Drawbridge"]))
        self.assertIn("- drawbridge-data:/data", text)
        self.assertRegex(text, r"(?m)^volumes:\n  drawbridge-data:")


class OpenClawTest(unittest.TestCase):
    def test_it_trusts_forwarded_headers_from_traefik(self):
        text = code(read(LOCAL["OpenClaw"]))
        self.assertIn("getent hosts dokploy-traefik", text)
        self.assertIn("trustedProxies", text)

    def test_shell_variables_are_escaped_for_compose(self):
        # A single $ would be replaced by compose before the shell sees it.
        block = code(read(LOCAL["OpenClaw"])).split("command:")[1].split("environment:")[0]
        self.assertNotRegex(block, r"(?<!\$)\$(?![\${])")


if __name__ == "__main__":
    unittest.main()
