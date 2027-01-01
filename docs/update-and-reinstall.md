# Update and reinstall

This page is for a server that already has the suite: it says what each way of running the installer keeps and what it deletes.

| You run | Apps | Docker volumes (databases, workflows, AI models) | Passwords in `/etc/dokploy-ai` |
|---|---|---|---|
| No mode | Nothing changes: the installer stops | Kept | Kept |
| `--update` | Installed again in place | **Kept** | Kept |
| `--wipe` | Those of the Dokploy project `Agentic Demos` are deleted, then installed again | **Deleted** with those apps | Kept |
| `--clean` | Those of every Dokploy project are deleted, then the suite is installed again | **Deleted** with those apps | Kept |
| `--uninstall` | Every container on the server is deleted | **All deleted**, also those of other software. `--keep-models` keeps the AI models. | Kept, unless you add `--purge-secrets` |
| `--firewall-only` | Nothing changes | Kept | Kept |

The installer makes no backup. These modes are new: unit tests cover the stop, the question and the firewall rules, but not the work inside Dokploy, and none of the modes has run on a real server yet. Back up first.

Older versions of the installer deleted every app of the project on a plain second run. The commands on this page fetch the current version before they start.

## Before you start

The one-line command refreshes the installer's own copy in `/opt/ubuntu-dokploy-ai` and discards edits made there. Keep your answers file somewhere else, for example `/root/answers.env`, and [pass it every time](configuration.md#the-answers-file).

If the server uses a Cloudflare Tunnel, always add `--ingress tunnel`. Without it the installer works in Let's Encrypt mode: it opens ports 80 and 443 in the host firewall and then checks for a DNS record that a tunnel server does not have.

## What a plain second run does

The installer looks for folders in `/etc/dokploy/compose` and `/etc/dokploy/applications`. If it finds one, it stops:

```text
ERROR: this host already has 11 app(s) in /etc/dokploy. Nothing was changed. Choose one:
  --update   redeploy the apps in place and keep their data
  --wipe     delete the apps WITH their data, then deploy again
```

If an installation broke off before its first app, there is nothing to protect. Run the same command again and it carries on.

## Update a running host

1. Copy the folders of the apps, because files in them can be lost (see below). Docker volumes are not in this copy.
   ```bash
   sudo cp -a /etc/dokploy/compose /root/compose-before-update
   ```
2. Run the update with the options you installed with. This example is for a tunnel; leave out `--ingress tunnel` if you use Let's Encrypt.
   ```bash
   curl -fsSL https://raw.githubusercontent.com/alshawwaf/ubuntu-dokploy-ai/main/install.sh | sudo bash -s -- --update --domain example.com --ingress tunnel --answers /root/answers.env
   ```

Each app is installed again from the latest commit of its branch, into the entry it already has in Dokploy. The installer finds that entry by name, by a former name, or by address. It creates apps that are new in the list.

### What an update can still lose

- **Files in an app's `code/` folder.** Dokploy empties this folder each time it installs an app, also when you press Deploy in Dokploy. Three apps are known to keep data there: AI Guardrails (`instance/`), Docs to Swagger (`data/`) and Flowise (`flowise_data/`). Copy back what you need from step 1.
- **Settings you edited in Dokploy.** The environment variables, repository, branch and compose path are written again from the installer's files. Put your own values in the answers file.
- **Domains you added in Dokploy** to an app of the suite. Its domains are replaced with the ones in `dokploy_config.json`.
- **Your own keys**, if you forget `--answers`.

Nothing converts data. If a new version of an app renames a volume or changes its database, move the data of that app by hand.

### What an update does to the server itself

An update repeats the host steps too:

- It resets the host firewall (`ufw`) to the installer's own rules. **If SSH listens on a port other than 22, you lock yourself out.**
- It writes `/etc/fail2ban/jail.local` again and sets root login over SSH to keys only.
- It restarts Traefik, so the apps are unreachable for a moment.

Add `--skip-harden` to leave the firewall, fail2ban and SSH alone.

## Start over

> [!CAUTION]
> `--wipe` deletes databases, workflows and AI models. This cannot be undone.

```bash
curl -fsSL https://raw.githubusercontent.com/alshawwaf/ubuntu-dokploy-ai/main/install.sh | sudo bash -s -- --wipe --domain example.com --ingress tunnel --answers /root/answers.env
```

The installer lists the apps and asks you to type the domain. Any other answer stops it before something is deleted. If it says `could not read the answer`, start it from its file:

```bash
sudo bash /opt/ubuntu-dokploy-ai/install.sh --wipe --domain example.com --ingress tunnel --answers /root/answers.env
```

Without a terminal, for example in a scheduled job, it stops unless you also write `--yes-delete-data`. With a terminal it always asks, also with that option.

What `--wipe` does not delete:

- apps in other Dokploy projects
- the passwords and the deploy keys
- a private app whose repository the server cannot read right now, because it could not be installed again

Script Builder is different. If you installed it with `ALLOW_SSH_REPOS=1`, `--wipe` deletes it, and it comes back only if you set the variable again.

### Every project: `--clean`

`--clean` deletes every project in Dokploy, also those you made yourself. It asks the same question as `--wipe`. Two differences matter:

- It also deletes private apps whose key does not work.
- It removes by force every container that publishes one of the ports 80, 443, 3000, 3020, 5433, 5678, 6380, 7860, 8082, 8085, 9000, 9090 or 9482, whoever started it. Traefik itself uses 80 and 443. If no app answers afterwards, run `--update`: it creates a missing Traefik container.

You cannot combine `--update` with `--wipe` or `--clean`.

## Remove everything

> [!CAUTION]
> `--uninstall` deletes **every** container and volume on the server, also those of other software.

```bash
sudo bash /opt/ubuntu-dokploy-ai/install.sh --uninstall --answers /root/answers.env
```

The installer lists what it will remove and what it keeps, then asks. Type `yes` to confirm. The question comes before the full-screen display starts. Without a terminal, for example in a script, it stops unless you add `--yes`, which skips the question.

| Option | Effect |
|---|---|
| `--yes` | No question |
| `--keep-images` | Keeps the downloaded images and the build cache, so the next installation downloads less |
| `--keep-models` | Keeps the volumes with `ollama` in their name, which hold the AI models |
| `--purge-secrets` | Also deletes the generated passwords and the deploy keys |
| `--remove-docker` | Also removes the Docker engine, `/var/lib/docker` and `/var/lib/containerd`. This deletes what the two keep options saved. |
| `--answers <file>` | Cloudflare token and account, needed to remove the tunnel and its DNS records |

**Removed:** all containers, volumes and unused networks, the Docker swarm, images (unless kept), `/etc/dokploy`, `cloudflared`, the Cloudflare tunnel with the DNS records that point to it, `/opt/cp-agentic-mcp-playground`, the filled-in settings files, and the installer's own entry in root's `authorized_keys`.

**Kept:** the firewall, fail2ban and SSH settings, the Docker engine, the passwords and deploy keys, your answers file, and the installer in `/opt/ubuntu-dokploy-ai`.

Without the Cloudflare token the tunnel stays at Cloudflare, and `/etc/cloudflared` stays on the server so that you can try again. If the server has no record of the tunnel and finds it only by name, it refuses to delete one that is in use, because it may belong to another server.

### Remove and install again, quickly

This keeps the images and the AI models:

```bash
sudo bash /opt/ubuntu-dokploy-ai/install.sh --uninstall --keep-images --keep-models --answers /root/answers.env
```

Then run the installation command from the [README](../README.md#set-it-up).

> [!CAUTION]
> Do not use `automation/utils/cleanup_and_install.sh` for this. It deletes every container, volume and image on the server without a question.

[Back to the README](../README.md)
