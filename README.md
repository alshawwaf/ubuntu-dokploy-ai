<p>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/readme/banner-light.svg">
  <img src="docs/readme/banner-light.svg" width="100%" alt="Ubuntu Dokploy AI at a glance: one command turns an empty Ubuntu server into a demo suite. You bring a server, a domain and an SSH key. The installer adds Docker, Dokploy and Traefik in 14 steps. You get the Dev Hub at hub.example.com, 12 apps in the list at 15 web addresses, 34 passwords and keys made for you, and 3 open ports. Five modes: install, update (keeps the data), wipe (deletes the apps), clean (every project) and uninstall (every container).">
</picture>
</p>

**One command turns an empty Ubuntu server into a suite of Check Point and AI demo apps, each at its own web address.** The installer sets up Docker (which runs the apps), Dokploy (the web page that manages them) and Traefik (which sends each address to the right app). It creates the passwords, closes the ports nobody needs, and checks at the end that every app answers.

<p align="center">
<a href="#set-it-up"><b>Set it up</b></a> &nbsp;·&nbsp; <a href="#what-do-you-want-to-do">Tasks</a> &nbsp;·&nbsp; <a href="#what-gets-installed">Apps</a> &nbsp;·&nbsp; <a href="#at-a-glance">At a glance</a> &nbsp;·&nbsp;
<a href="#how-it-works">How it works</a> &nbsp;·&nbsp; <a href="#repository-map">Repository map</a> &nbsp;·&nbsp; <a href="#tests">Tests</a> &nbsp;·&nbsp; <a href="#documentation">Documentation</a>
</p>

## Set it up

#### What you need

| Need | Why |
|---|---|
| An empty **Ubuntu** server, with an **SSH key** for root or another user with `sudo` | The installer changes the whole machine. It also ends root sign-in with a password, so without a key or a second user you lock yourself out. |
| A **public IP address** with ports 80 and 443 reachable | Visitors and the certificate service (Let's Encrypt) come in there. No public address? See [the tunnel](#no-public-address) below. |
| A **domain** you control | Every app gets a name under it, such as `hub.example.com`. |

> [!WARNING]
> **Does the server already have apps from this installer?** A plain second run stops and changes nothing. You choose what happens:
> - `--update` installs the apps again in place and **deletes no app and no Docker volume** (the storage that holds databases, workflows and models). It does replace settings and domains you edited in Dokploy, and files an app keeps in its `code/` folder are lost. [Read this first](docs/update-and-reinstall.md#update-a-running-host).
> - `--wipe` **deletes the apps of the Dokploy project with their data**, then installs again.
> - `--clean` **deletes every Dokploy project on the server with its data**, then installs again.
> - `--uninstall` **deletes every container and volume on the server**, also those this installer did not create.
>
> The installer makes no backup, and a deletion cannot be undone.

#### Steps (write your own domain wherever you see `example.com`)

1. At your DNS provider, add one record that sends every name under the domain to the server.
   ```text
   Type: A    Name: *    Value: <SERVER_IP>    TTL: 3600
   ```
2. Log in to the server as root, or as a user who may use `sudo`.
   ```bash
   ssh root@<SERVER_IP>
   ```
3. Start the installer.
   ```bash
   curl -fsSL https://raw.githubusercontent.com/alshawwaf/ubuntu-dokploy-ai/main/install.sh | sudo bash -s -- --domain example.com
   ```
4. Wait for "provisioning complete", then press a key. If your connection drops, the installation goes on. Follow it with `sudo tail -f /var/log/dokploy-ai-install.log`.
5. Show the password of the Dev Hub, the start page of the suite.
   ```bash
   sudo grep '^DEV_HUB_SUPERADMIN_PASSWORD=' /etc/dokploy-ai/secrets.env
   ```
6. Open `https://hub.example.com` and sign in as `admin@example.com` with that password.

<a id="no-public-address"></a>
<details>
<summary><b>No public address? Use a Cloudflare Tunnel instead</b></summary>

A Cloudflare Tunnel is an outgoing connection from your server to Cloudflare, which then receives the visitors. It suits a server at home or behind an office router. You need the domain on Cloudflare, an API token and your account ID in a [small file](docs/tunnel-ingress.md#set-it-up). Skip step 1, and in step 3 run:

```bash
curl -fsSL https://raw.githubusercontent.com/alshawwaf/ubuntu-dokploy-ai/main/install.sh | sudo bash -s -- --domain example.com --ingress tunnel --answers /root/answers.env
```

</details>

#### What you should see

```text
 Provisioning complete.
  Domain            : example.com
  Dev hub           : https://hub.example.com
  Admin email       : admin@example.com
```

A first run also warns that CP Agentic MCP Playground was skipped. That is expected: its repository is private and [needs a key](docs/private-repositories.md).

#### If it goes wrong

| You see | What to do |
|---|---|
| `run as root (use sudo)` | Start the command with `sudo`, as in step 3. |
| `this host already has ... app(s)` | Nothing was changed. Read the warning above, then choose `--update` or `--wipe`. |
| `DNS not ready` | Add the record printed above the message, wait until it is known, and run step 3 again. |
| `... skipped: this host cannot read the private repository` | The other apps are fine. [Add the key](docs/private-repositories.md) for this one. |
| `one or more apps did not come up in time` | They may still be starting. Look in the log from step 4, then in [Operations](docs/operations.md). |

## What do you want to do?

<table>
<tr>
<td width="33%" valign="top"><a href="docs/tunnel-ingress.md"><img src="docs/readme/task-tunnel.svg" width="48" height="48" alt="Tunnel icon: a cloud"></a><br>
<b><a href="docs/tunnel-ingress.md">Install behind a Cloudflare Tunnel</a></b><br>For a server without a public address.</td>
<td width="33%" valign="top"><a href="docs/update-and-reinstall.md#update-a-running-host"><img src="docs/readme/task-update.svg" width="48" height="48" alt="Update icon: two circular arrows"></a><br>
<b><a href="docs/update-and-reinstall.md#update-a-running-host">Update a running host</a></b><br>Get the latest apps and keep the databases.</td>
<td width="33%" valign="top"><a href="docs/update-and-reinstall.md#start-over"><img src="docs/readme/task-wipe.svg" width="48" height="48" alt="Start over icon: an arrow that turns back"></a><br>
<b><a href="docs/update-and-reinstall.md#start-over">Start over</a></b><br>Delete the apps and their data, then install again.</td>
</tr>
<tr>
<td width="33%" valign="top"><a href="docs/private-repositories.md"><img src="docs/readme/task-key.svg" width="48" height="48" alt="Key icon: a key"></a><br>
<b><a href="docs/private-repositories.md">Add a private repository</a></b><br>One read-only key for each private app.</td>
<td width="33%" valign="top"><a href="docs/security.md#app-ports-for-the-lab-network"><img src="docs/readme/task-ports.svg" width="48" height="48" alt="Port icon: a plug"></a><br>
<b><a href="docs/security.md#app-ports-for-the-lab-network">Open lab ports for an app</a></b><br>Let chosen networks reach the syslog port of Drawbridge.</td>
<td width="33%" valign="top"><a href="docs/update-and-reinstall.md#remove-everything"><img src="docs/readme/task-remove.svg" width="48" height="48" alt="Remove icon: a bin"></a><br>
<b><a href="docs/update-and-reinstall.md#remove-everything">Remove everything</a></b><br>Take the suite off the server.</td>
</tr>
</table>

## What gets installed

The list comes from [`automation/dokploy_config.json`](automation/dokploy_config.json). Addresses are shown without your domain.

| App | What it is | Address |
|---|---|---|
| **Dev Hub** | Start page that shows the other apps as a desktop | `hub.` |
| **PolicyPilot** | Turns plain requests into Check Point access rules | `policypilot.` |
| **Drawbridge** | Simulated datacenter feeds for CloudGuard demos | `dcsim.` |
| **Threat Prevention Server** | Test target for threat prevention demos | `threat.` |
| **Identity Provider (IdP)** | SAML and SCIM sign-in simulator | `idp.` |
| **Docs to Swagger** | Check Point API documents as OpenAPI pages | `swagger.` |
| **Training Portal** | Hands-on labs | `training.` |
| **AI Basic Training** | Introduction to AI | `learn.` |
| **AI Guardrails Playground** | Tests protection against prompt attacks | `guardrails.` |
| **OpenClaw** | AI assistant gateway | `claw.` |
| **CP Agentic MCP Playground** (needs a key) | AI agents: n8n, Open WebUI, Flowise, Langflow | `n8n.` `chat.` `flowise.` `langflow.` |
| **Script Builder** (skipped unless you [turn it on](docs/private-repositories.md#script-builder)) | Writes Check Point configuration scripts | `scriptbuilder.` |

## At a glance

| Fact | Value |
|---|---|
| Ubuntu version | Not checked: the installer only needs root and `apt-get`. The notes of this project name 22.04 and 24.04. |
| Open ports | 22, 80 and 443. In tunnel mode the host firewall opens only 22 ([details](docs/security.md#what-is-open)). |
| Generated passwords | `/etc/dokploy-ai/secrets.env`, readable by root only, used again on every run. Keys of private apps are next to it in `deploy-keys/`. |
| Your own keys | A file you write from [`answers.env.example`](answers.env.example), passed with `--answers`. [Pass it on every run](docs/configuration.md). |
| Dokploy page | Through `ssh -L 3000:localhost:3000 root@<SERVER_IP>` at `http://localhost:3000`, or `https://dokploy.example.com` in tunnel mode |
| Main options | `--domain` `--ingress` `--answers` `--update` `--wipe` `--clean` `--uninstall` `--firewall-only` `--lab-cidrs` `--help` ([all options](docs/how-the-installer-works.md#options)) |

## How it works

[`install.sh`](install.sh) runs 14 steps, in this order ([full list](docs/how-the-installer-works.md#the-14-steps)):

1. **Check.** It stops if the server already has apps and you did not choose a mode.
2. **Protect.** It closes the firewall, then installs Docker, Dokploy and Traefik and secures SSH.
3. **Prepare.** It creates the passwords, the tunnel (if chosen) and the keys of private apps, and checks the DNS record.
4. **Install.** It asks Dokploy to start the Dev Hub and the light apps, then the three heavy ones.
5. **Verify.** It waits up to 45 minutes until every app runs and answers. AI models continue to download afterwards.

## Repository map

```text
ubuntu-dokploy-ai
├── install.sh                 the installer: install, update, wipe, uninstall
├── answers.env.example        template for your domain and your own keys
├── automation/
│   ├── dokploy_config.json    the list of apps
│   ├── dokploy_automate.py    talks to Dokploy: projects, apps, domains, deploy keys
│   ├── bootstrap_secrets.py   creates passwords and fills in the settings files
│   ├── firewall_rules.py      rules for the ports of containers
│   ├── setup_tunnel.py        Cloudflare Tunnel
│   └── envs/  utils/          settings templates; final check and helper scripts
├── docs/                      the pages listed below
└── tests/                     unit tests
```

## Tests

```bash
python3 -m unittest discover -s tests
```

There are 40 tests and they need no server. 13 cover the firewall rules and 13 cover `install.sh`: finding existing apps, the question before a deletion or an uninstall, and file permissions (skipped on Windows). 6 cover the generated key of the Dev Hub, and 8 cover the compose files the installer sends to Dokploy itself. Nothing tests what `--update`, `--wipe` and the deploy keys do inside Dokploy, and these new modes have **not yet run on a real server**. Try them on a server you can lose.

## Documentation

| You want to | Read |
|---|---|
| Set your own keys, passwords or AI models | [Configuration](docs/configuration.md) |
| Update, start over or remove everything | [Update and reinstall](docs/update-and-reinstall.md) |
| Install without a public address | [Cloudflare Tunnel](docs/tunnel-ingress.md) |
| Add an app from a private repository | [Private repositories](docs/private-repositories.md) |
| Know what is open, or open a lab port | [Security](docs/security.md) |
| Look up a step, an option or a variable | [How the installer works](docs/how-the-installer-works.md) |
| Solve a problem on a running server | [Operations](docs/operations.md) |
| Install on a remote server from your computer | [Remote setup](docs/manual_setup_guide.md) |
| Connect a browser to OpenClaw, or present the platform | [OpenClaw](docs/openclaw.md), [Platform overview](docs/PLATFORM_OVERVIEW.md) |
| Know why the security steps exist | Incidents of [24 March](docs/incident-report-2026-03-24.md) and [31 March 2026](docs/incident-report-2026-03-31.md), [abuse reports](docs/abuse-reports.md) |
| Script the Dokploy API | [Reference](docs/reference/README.md) and [API notes](docs/reference/lab-bootstrap-README.md) |

<p align="center"><sub>One command, one server, one domain. Part of the <a href="https://github.com/alshawwaf/dev-hub">Dev Hub</a> suite.</sub></p>
