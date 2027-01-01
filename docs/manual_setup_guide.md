# Remote setup from your own computer

This page is for installing the apps on a remote server by running `dokploy_automate.py` on your own computer, without running `install.sh` on the server.

> [!NOTE]
> The normal way is the one-line command in the [README](../README.md#set-it-up). It does more: this way has no DNS check, no tunnel and no check at the end.

## What you need

| Need | Why |
|---|---|
| A server where **Dokploy already runs** and answers at `http://<SERVER_IP>:3000` | The script waits up to 5 minutes for it and then ends. It does not install Dokploy. |
| An SSH user on the server with `sudo` and no password question, **not root** | See the warning below |
| An SSH key pair on your computer, allowed for that user | The script signs in with it |
| A DNS record `*` of type `A` that points to the server | Every app gets its own name |
| Python 3 with `requests` and `paramiko` on your computer | If they are missing, the script installs them with `pip` |

> [!WARNING]
> The script changes the server:
> - It **replaces** root's `authorized_keys` with Dokploy's key when it registers the server. Keys that were there are gone, so do not sign in as root.
> - It resets the firewall to ports 22, 80 and 443, which also closes port 3000. It also turns on SSH sign-in with a password. `--skip-harden` leaves both out.

## Steps

1. If the server has no Dokploy yet, install it there. It brings Docker with it.
   ```bash
   curl -sSL https://dokploy.com/install.sh | sudo sh
   ```
2. On your computer, get the repository.
   ```bash
   git clone https://github.com/alshawwaf/ubuntu-dokploy-ai.git
   cd ubuntu-dokploy-ai
   ```
3. Write your [answers file](configuration.md) and create the passwords. Git ignores both files.
   ```bash
   cp answers.env.example answers.env
   python3 automation/bootstrap_secrets.py --domain example.com \
     --answers answers.env --store ./secrets.env
   ```
4. Name the outside network interface **of the server** (default `eth0`). The container firewall uses it.
   ```bash
   export WAN_IFACE=eth0
   ```
5. Install the apps.
   ```bash
   python3 automation/dokploy_automate.py \
     --url "http://<SERVER_IP>:3000" \
     --domain example.com \
     --email admin@example.com --password "<Dokploy password>" \
     --ssh-user "<SSH_USER>" \
     --ssh-private ~/.ssh/id_rsa --ssh-public ~/.ssh/id_rsa.pub \
     --config automation/dokploy_config.json
   ```

Run it from the folder of the repository, and always pass `--config`: the default looks for the file in the current folder.

## Arguments of `dokploy_automate.py`

| Argument | Default | What it does |
|---|---|---|
| `--url` | required | Address of Dokploy |
| `--email`, `--password` | required | Dokploy sign-in. The account is created if Dokploy has none. |
| `--domain` | `ROOT_DOMAIN` | The domain. Required in one of the two forms. |
| `--ip` | from `--url` | Address of the server |
| `--local-server` | off | The apps run on the Dokploy server itself; nothing is done over SSH to register it. `install.sh` uses this. |
| `--ssh-user` | `adminuser` | SSH user |
| `--ssh-password` | none | SSH password, if you have no key |
| `--ssh-private`, `--ssh-public` | `~/.ssh/id_rsa`, `~/.ssh/id_rsa.pub` | SSH key files |
| `--config` | `dokploy_config.json` | The list of apps |
| `--project` | `Agentic Demos` | Name of the Dokploy project |
| `--app <name>` | all | Only apps with this text in their name |
| `--tier` | `all` | `core` (light apps), `heavy` or `all` |
| `--update` | off | Deletes nothing and uses the entry each app already has |
| `--wipe` | off | First deletes the apps in the project **with their data**. Cannot be combined with `--update`, `--no-purge` or `--app`. |
| `--clean` | off | First deletes **every** project, and the servers registered in Dokploy. **This script does not ask before it deletes.** |
| `--keys-only` | off | Only creates and tests the [deploy keys](private-repositories.md) |
| `--checkout <app>=<folder>` | none | With `--keys-only`: also downloads that app's repository |
| `--skip-harden` | off | No changes to firewall, fail2ban and SSH |
| `--no-purge` | off | No effect. Kept for older commands. |

`DEPLOY_KEYS_DIR` sets the folder of the deploy keys (default `/etc/dokploy-ai/deploy-keys`, or `~/.dokploy-ai/deploy-keys` if you may not write there).

## If it goes wrong

| You see | What to do |
|---|---|
| `Timeout waiting for Dokploy` | Nothing answers at `--url`. Check that Dokploy runs and that port 3000 is reachable from your computer. |
| `Error: SSH keys not found` | Pass the right files with `--ssh-private` and `--ssh-public`, or use `--ssh-password`. |
| `Error loading config file` | Pass `--config automation/dokploy_config.json` and start from the folder of the repository. |
| `Permission denied` during SSH commands | The user needs your public key in `~/.ssh/authorized_keys` and `sudo` without a password question. |
| `zodError` or `400 Invalid JSON` | Dokploy did not accept a request. See the [API notes](reference/lab-bootstrap-README.md). |

[Back to the README](../README.md)
