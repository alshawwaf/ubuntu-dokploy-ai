#!/usr/bin/env python3
"""
firewall_rules.py: the DOCKER-USER rules for ports that containers publish.

Docker rewrites the destination (DNAT) before a packet reaches DOCKER-USER, so
`--dport` there is the CONTAINER port: a container published as 5050->80 would
match a rule for port 80. The rules therefore match the port the client
connected to, with `-m conntrack --ctorigdstport`.

Used by install.sh (it updates /etc/ufw/after.rules in place) and by
harden_server() in dokploy_automate.py. Standard library only.
"""

import argparse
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


def docker_user_lines(wan_iface):
    """The DOCKER-USER chain as iptables-restore lines, in order."""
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
    parser.add_argument("--wan-iface", required=True, help="Outside interface")
    parser.add_argument("--after-rules", help="File to update, e.g. /etc/ufw/after.rules (default: print the chain)")
    args = parser.parse_args()
    try:
        chain = docker_user_lines(args.wan_iface)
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
