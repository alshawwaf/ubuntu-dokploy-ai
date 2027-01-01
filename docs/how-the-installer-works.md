# How the installer works

This page is for looking things up: what each step of `install.sh` does, and every option and variable it knows.

## The 14 steps

| # | Step | What happens |
|---|---|---|
| 1 | Preflight checks | Finds the repository, the domain and the way in (Let's Encrypt or tunnel). Before this step it checks for root, `apt-get` and [existing apps](update-and-reinstall.md#what-a-plain-second-run-does). |
| 2 | Base packages | Installs Python, git, `ufw`, `fail2ban` and automatic security updates from Ubuntu. Finds the public IP address and the outside network interface. |
| 3 | Base firewall | Resets `ufw`, refuses incoming connections and opens 22, 80 and 443 (only 22 in tunnel mode) |
| 4 | Docker engine | Installs Docker if it is missing and sets its address ranges to `10.201.0.0/16` and `10.202.0.0/16`, so that they do not [collide with a `192.168` network](operations.md#docker-address-pools--the-192168-ssh-lockout-trap) |
| 5 | Dokploy platform | Installs Dokploy if it is missing, creates or starts its Traefik container if needed, and sets the lifetime of the next [swarm certificates](operations.md#swarm-certificate-expired-dokploy-does-not-start) to 10 years |
| 6 | Traefik hubframe middleware | Lets the Dev Hub [show the apps in its windows](security.md#apps-inside-the-dev-hub) |
| 7 | Host hardening | Writes the container firewall rules, sets up fail2ban, security updates and SSH ([details](security.md#what-the-installer-changes)) |
| 8 | Loopback SSH key | Creates a key for root and allows it on this server |
| 9 | Secrets and env rendering | Creates missing passwords and fills in the settings file of each app ([details](configuration.md#where-the-passwords-come-from)) |
| 10 | Cloudflare Tunnel ingress | Tunnel mode only: sets up [the tunnel](tunnel-ingress.md) and the sign-in for `dokploy.<domain>` |
| 11 | Agentic playground fetch | Creates and tests the keys of [private apps](private-repositories.md), and downloads a reference copy of CP Agentic MCP Playground |
| 12 | DNS pre-check | Let's Encrypt mode only: checks that every app name leads to this server, and stops with the record to add if not |
| 13 | Core apps | With `--wipe` or `--clean`, deletes first. Then starts the Dev Hub and the light apps. |
| 14 | AI stack | Starts AI Guardrails, OpenClaw and CP Agentic MCP Playground, then checks all apps together |

`--skip-harden` skips steps 3 and 7.

Dokploy installs the apps one after another, in the order they were sent. The compose file of most apps lives in the app's own repository, so that repository decides whether the server downloads a finished image or builds one. OpenClaw and the Identity Provider use the files in [`automation/`](../automation/).

### The check at the end

[`verify_deployment.py`](../automation/utils/verify_deployment.py) looks at three things for each app: the state Dokploy reports, the containers that really run, and whether Traefik answers for the app's addresses. An app counts as up only when all three are good. The check waits up to 45 minutes. If some app is still missing then, the run ends with a warning, not with an error.

AI models are not part of the check. They download in the background, and the chat apps answer once their model is there:

```bash
sudo docker logs -f ollama-pull-models-cpu
sudo docker exec ollama-cpu ollama list
```

## The display

On a terminal the installer shows a full-screen display with the steps, the apps and the latest output. Press `d` to hide or show the output. At the end it waits for a key, for at most 10 minutes, and then prints a summary. Without a terminal, or with `--plain`, it prints simple lines.

The full output is always in `/var/log/dokploy-ai-install.log`.

If your SSH connection drops, the run goes on without a display. To return to the display itself after a drop, start the installer inside `tmux`.

The one-line command first saves the repository to `/opt/ubuntu-dokploy-ai` and then runs from there. On later runs it refreshes that folder to the latest published version. If you start `install.sh` from a file, it uses that file as it is and does not refresh itself.

## Options

| Option | What it does |
|---|---|
| `--domain <domain>` | The domain. Required, unless it is in `ROOT_DOMAIN` or in the answers file. |
| `--answers <file>` | The [answers file](configuration.md) (default `answers.env`). Use a full path. |
| `--ingress <mode>` | `letsencrypt` (default) or `tunnel` |
| `--admin-email <e-mail>` | Dokploy sign-in (default `admin@<domain>`) |
| `--admin-password <password>` | Dokploy password (default: generated and stored) |
| `--store <file>` | Where the generated passwords are kept (default `/etc/dokploy-ai/secrets.env`) |
| `--lab-cidrs <networks>` | Networks that may reach [ports besides 80 and 443](security.md#app-ports-for-the-lab-network), separated by commas |
| `--firewall-only` | Writes only those port rules, then stops. Cannot be combined with `--update`, `--wipe`, `--clean`, `--uninstall` or `--skip-harden`. |
| `--update` | [Installs the apps again in place](update-and-reinstall.md#update-a-running-host) |
| `--wipe` | [Deletes the apps of the project with their data](update-and-reinstall.md#start-over), then installs |
| `--clean` | [Deletes every Dokploy project with its data](update-and-reinstall.md#every-project---clean), then installs |
| `--yes-delete-data` | Confirms `--wipe` or `--clean` when there is no terminal |
| `--skip-harden` | No changes to the firewall, fail2ban or SSH |
| `--skip-docker` | Uses the installed Docker as it is |
| `--skip-dns-check` | Installs without checking the DNS record |
| `--dns-warn-only` | Reports DNS problems and goes on |
| `--plain` | Simple output |
| `--big` | Text in double width, on terminals that can show it |
| `--uninstall` | [Removes everything](update-and-reinstall.md#remove-everything). Goes with `--yes`, `--keep-images`, `--keep-models`, `--purge-secrets` and `--remove-docker`. |
| `-h`, `--help` | Shows the help text |

## Environment variables

`sudo` drops the variables of your own session, so write them after the word `sudo`, for example `sudo WAN_IFACE=ens192 bash install.sh ...`. An option wins over a variable.

| Variable | What it does |
|---|---|
| `ROOT_DOMAIN`, `INGRESS_MODE`, `ANSWERS`, `STORE`, `LAB_CIDRS` | The same as `--domain`, `--ingress`, `--answers`, `--store`, `--lab-cidrs` |
| `DOKPLOY_ADMIN_EMAIL`, `DOKPLOY_ADMIN_PASSWORD` | The same as `--admin-email`, `--admin-password` |
| `SKIP_HARDEN`, `SKIP_DOCKER`, `SKIP_DNS_CHECK`, `DNS_WARN_ONLY` | `1` is the same as the option with that name |
| `WAN_IFACE` | The outside network interface (default: the one of the default route) |
| `ALLOW_SSH_REPOS` | `1` installs apps with an SSH address that are not marked private ([Script Builder](private-repositories.md#script-builder)) |
| `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_TUNNEL_NAME`, `CLOUDFLARE_RECREATE_TUNNEL`, `DOKPLOY_GATE_USER`, `DOKPLOY_GATE_PASSWORD` | The [tunnel settings](tunnel-ingress.md), instead of the answers file |
| `REPO_URL`, `INSTALL_DIR` | Where the installer comes from, and its folder (default `/opt/ubuntu-dokploy-ai`) |
| `AGENTIC_DIR` | Folder of the reference copy (default `/opt/cp-agentic-mcp-playground`) |
| `VERIFY_TIMEOUT`, `VERIFY_INTERVAL` | Longest wait of the check at the end, and the pause between two looks, in seconds (default `2700` and `3`) |
| `RUN_LOG` | The log file |
| `NO_RICH_UI`, `BIG` | `1` is the same as `--plain` and `--big` |
| `HOLD`, `UI_HOLD_TIMEOUT` | `HOLD=0` does not wait for a key at the end; the second is the longest wait in seconds (default `600`) |

The modes that delete data (`--wipe`, `--clean`, `--uninstall`) have no variable: they work only as options on the command line.

[Back to the README](../README.md)
