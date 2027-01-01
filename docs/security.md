# Security

This page says what the installer closes, what stays open, and how to open a lab port for an app.

The measures answer two break-ins on a lab server in 2026: an open database with a default password ([24 March](incident-report-2026-03-24.md)) and a Langflow weakness reached past the front door ([31 March](incident-report-2026-03-31.md)).

## What the installer changes

| Measure | What it does |
|---|---|
| **Host firewall** (`ufw`) | Refuses incoming connections, except 22, 80 and 443. In tunnel mode it opens only 22. |
| **Container firewall** (`DOCKER-USER`) | Docker forwards traffic to containers before `ufw` sees it. These rules drop everything from outside except connections to 80 and 443, so apps are reached through Traefik only. They look at the port the visitor used: a container published as `5050->80` stays closed. |
| **fail2ban** | Blocks an address for one hour after 5 failed SSH sign-ins within 10 minutes |
| **SSH** | Root can sign in with a key only. Other users keep their sign-in. |
| **Security updates** | Ubuntu installs them by itself (`unattended-upgrades`) |
| **Record of keys** | Lists the login users and their `authorized_keys` in `/etc/dokploy-ai/audit-baseline.txt`, so that you can spot a new one later |
| **File permissions** | After every run, `/etc/dokploy` is `755` and the apps' `code/.env` files are `600` |
| **Passwords** | Generated on the server, never in the repository ([details](configuration.md#where-the-passwords-come-from)) |

`--skip-harden` leaves out both firewalls, fail2ban, SSH, security updates and the record of keys. Use it only if something else protects the server.

If you deploy an app from the Dokploy page, Dokploy writes its `.env` file again. The next `--update` sets the permission again.

The container firewall needs the name of the outside network interface. The installer finds it from the default route and stops if it cannot. To set it yourself, start the installer with `sudo WAN_IFACE=<interface>`.

### On VMware

On a virtual machine with a `vmxnet3` network card, the installer switches off the card's offloading functions. They could damage long connections under load, which ended SSH sessions with `message authentication code incorrect`.

### Apps inside the Dev Hub

Browsers normally refuse to show one site inside another. So that the Dev Hub can show the apps, Traefik removes the `X-Frame-Options` header from every app and allows framing by the app itself and by `https://hub.<domain>` only.

## What is open

| Port | Who can reach it |
|---|---|
| 22 (SSH) | Everyone |
| 80, 443 | Everyone. See the note on tunnel mode. |
| 3000 (Dokploy) | Only the server itself. Use `ssh -L 3000:localhost:3000 root@<SERVER_IP>` and open `http://localhost:3000`. |
| 5514 (Drawbridge) | Closed, until you name the networks |
| Every other container port | Closed from outside |

**In tunnel mode** the host firewall opens only port 22, but the container firewall accepts 80 and 443 in both modes. Traefik publishes these two ports through Docker, so machines on the same network may still reach it. From the internet, a server without a public address is reachable only through the tunnel.

The container rules cover IPv4 on the outside interface. They do not filter other interfaces.

## App ports for the lab network

Some apps need a port that cannot go through Traefik because it does not carry web traffic. They are listed under `host_ports` in [`dokploy_config.json`](../automation/dokploy_config.json). Today there is one:

| App | Port | Purpose |
|---|---|---|
| Drawbridge | `5514`, UDP and TCP | Receives syslog messages, for example from Check Point Log Exporter |

The installer gives Drawbridge its own compose file, [`drawbridge-compose.yml`](../automation/drawbridge-compose.yml), which publishes these two ports. The file in the Drawbridge repository publishes none.

These ports are closed until you name the networks that may use them. The summary of each run says which state they are in.

1. Write the networks into your answers file, so that later runs keep the port open.
   ```env
   LAB_CIDRS=192.0.2.0/24,198.51.100.0/24
   ```
2. Apply only the port rules. No app is touched.
   ```bash
   sudo bash /opt/ubuntu-dokploy-ai/install.sh --firewall-only --answers /root/answers.env
   ```

You can also pass the networks once with `--lab-cidrs 192.0.2.0/24`. The installer does not store them: a later run without the value closes the ports again.

`--firewall-only` rewrites the `DOCKER-USER` rules in `/etc/ufw/after.rules` and reloads `ufw`. If `ufw` refuses the new rules, the previous file comes back.

### Open a port for another app

Publish the port in the app's compose file, then list it in the app's entry in `dokploy_config.json`, in your own copy of this repository:

```json
"host_ports": [{"port": 5514, "proto": "udp"}, {"port": 5514, "proto": "tcp"}]
```

`port` is the port on the server, not the one inside the container. Then apply the rules as above, with `install.sh` from your copy.

If the port stays closed, see [An app port besides 80/443 is not reachable](operations.md#an-app-port-besides-80443-is-not-reachable).

[Back to the README](../README.md)
