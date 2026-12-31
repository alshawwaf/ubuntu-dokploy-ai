#!/usr/bin/env python3
"""
firewall_rules.py: the DOCKER-USER rules for ports that containers publish.

Docker rewrites the destination (DNAT) before a packet reaches DOCKER-USER, so
`--dport` there is the CONTAINER port: a container published as 5050->80 would
match a rule for port 80. The rules therefore match the port the client
connected to, with `-m conntrack --ctorigdstport`.

Ports 80 and 443 are open to everyone. Other ports an app needs are listed in
dokploy_config.json ("host_ports") and open only for the networks in LAB_CIDRS.

Used by install.sh (it updates /etc/ufw/after.rules in place) and by
harden_server() in dokploy_automate.py. Standard library only.
"""

import argparse
import ipaddress
import json
import os
import re
import sys

WEB_PORTS = (80, 443)

_MARKER = "# DOCKER-USER: written by ubuntu-dokploy-ai (automation/firewall_rules.py)"
_CHAIN_LINE = re.compile(r"^(:|-[AI]\s+)DOCKER-USER(\s|$)")
_IFACE = re.compile(r"^[A-Za-z0-9_.@:-]{1,15}$")

# Ubuntu's own after.rules, for a host where the file is missing.
_TEMPLATE = """#
# rules.input-after
#
*filter
:ufw-after-input - [0:0]
:ufw-after-output - [0:0]
:ufw-after-forward - [0:0]

-A ufw-after-input -p udp --dport 137 -j ufw-skip-to-policy-input
-A ufw-after-input -p udp --dport 138 -j ufw-skip-to-policy-input
-A ufw-after-input -p tcp --dport 139 -j ufw-skip-to-policy-input
-A ufw-after-input -p tcp --dport 445 -j ufw-skip-to-policy-input
-A ufw-after-input -p udp --dport 67 -j ufw-skip-to-policy-input
-A ufw-after-input -p udp --dport 68 -j ufw-skip-to-policy-input
-A ufw-after-input -m addrtype --dst-type BROADCAST -j ufw-skip-to-policy-input

COMMIT
"""


def parse_cidrs(text):
    """'192.0.2.0/24, 198.51.100.7' -> ['192.0.2.0/24', '198.51.100.7/32']."""
    cidrs = []
    for item in re.split(r"[,\s]+", (text or "").strip()):
        if not item:
            continue
        try:
            cidr = str(ipaddress.IPv4Network(item, strict=False))
        except ValueError:
            raise ValueError(f"LAB_CIDRS: {item!r} is not an IPv4 network such as 192.0.2.0/24") from None
        if cidr not in cidrs:
            cidrs.append(cidr)
    return cidrs


def host_ports(app_configs):
    """[(app name, port, proto)] from the optional "host_ports" lists."""
    found = []
    for app in app_configs:
        for entry in app.get("host_ports", []):
            port, proto = entry.get("port"), entry.get("proto", "tcp")
            if type(port) is not int or not 1 <= port <= 65535 or proto not in ("tcp", "udp"):
                raise ValueError(f"{app.get('name')}: invalid host_ports entry {entry}")
            found.append((app["name"], port, proto))
    return found


def summary(ports, cidrs):
    """One line per app that has host ports: open for which networks, or closed."""
    apps = {}
    for name, port, proto in ports:
        apps.setdefault(name, []).append(f"{port}/{proto}")
    state = f"open for {', '.join(cidrs)}" if cidrs else "closed (LAB_CIDRS is not set)"
    return [f"{name} {', '.join(items)}: {state}" for name, items in apps.items()]


def docker_user_lines(wan_iface, ports=(), cidrs=()):
    """The DOCKER-USER chain as iptables-restore lines, in order.

    `ports` comes from host_ports(), `cidrs` from parse_cidrs().
    """
    if not _IFACE.match(wan_iface or ""):
        raise ValueError(f"invalid interface name: {wan_iface!r}")
    chain = f"-A DOCKER-USER -i {wan_iface}"
    lines = [
        _MARKER,
        ":DOCKER-USER - [0:0]",
        "-A DOCKER-USER -m conntrack --ctstate RELATED,ESTABLISHED -j RETURN",
    ]
    for port in WEB_PORTS:
        lines.append(f"{chain} -p tcp -m conntrack --ctorigdstport {port} -j RETURN")
    for port, proto in dict.fromkeys((port, proto) for _, port, proto in ports):
        for cidr in cidrs:
            lines.append(f"{chain} -s {cidr} -p {proto} -m conntrack --ctorigdstport {port} -j RETURN")
    lines.append(f"{chain} -j DROP")
    return lines


def merge_after_rules(existing, chain_lines):
    """Put the chain into the text of an after.rules file.

    Every DOCKER-USER line already there is replaced, so a second run changes
    nothing. All other lines stay. Returns (new text, rules that went away).
    """
    lines = (existing or "").splitlines()
    if "*filter" not in [line.strip() for line in lines]:
        lines = _TEMPLATE.splitlines()
    kept, removed, position = [], [], None
    for line in lines:
        text = line.strip()
        if text == _MARKER or _CHAIN_LINE.match(text):
            if position is None:
                position = len(kept)
            removed.append(text)
        else:
            kept.append(line)
    if position is None:
        start = [line.strip() for line in kept].index("*filter")
        commits = [i for i, line in enumerate(kept) if i > start and line.strip() == "COMMIT"]
        if not commits:
            raise ValueError("the *filter table has no COMMIT line")
        position = commits[0]
    merged = kept[:position] + list(chain_lines) + kept[position:]
    gone = [line for line in removed if line.startswith("-") and line not in chain_lines]
    return "\n".join(merged) + "\n", gone


def update_file(path, chain_lines):
    """Write the chain into `path`. Returns (changed, rules that went away)."""
    existing = ""
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            existing = fh.read()
    text, gone = merge_after_rules(existing, chain_lines)
    if text == existing:
        return False, gone
    # In place, not through a rename: owner and mode of the ufw file stay.
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    return True, gone


def main():
    parser = argparse.ArgumentParser(description="Write the DOCKER-USER rules into a ufw after.rules file")
    parser.add_argument("--wan-iface", help="Outside interface")
    parser.add_argument("--config", help="App list with the optional host_ports (dokploy_config.json)")
    parser.add_argument("--lab-cidrs", default="", help="Networks that may reach the host_ports, comma-separated")
    parser.add_argument("--summary", action="store_true", help="Only say which host_ports are open")
    parser.add_argument("--after-rules", help="File to update, e.g. /etc/ufw/after.rules (default: print the chain)")
    args = parser.parse_args()
    try:
        ports = []
        if args.config:
            with open(args.config, encoding="utf-8") as fh:
                ports = host_ports(json.load(fh))
        cidrs = parse_cidrs(args.lab_cidrs)
        if args.summary:
            print("\n".join(summary(ports, cidrs)))
            return
        chain = docker_user_lines(args.wan_iface, ports, cidrs)
        if not args.after_rules:
            print("\n".join(chain))
            return
        changed, gone = update_file(args.after_rules, chain)
    except (OSError, ValueError) as exc:
        sys.exit(f"Error: {exc}")
    for rule in gone:
        print(f"replaced: {rule}")
    print(f"{args.after_rules}: {'updated' if changed else 'already up to date'}")


if __name__ == "__main__":
    main()
