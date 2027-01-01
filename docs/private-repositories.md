# Private repositories

This page is for apps whose source code is not public on GitHub: how the server gets a key to read them.

Most apps come from public repositories and need nothing. An app marked `"private": true` in [`dokploy_config.json`](../automation/dokploy_config.json) is read with a deploy key: an SSH key that opens one GitHub repository only. Each private app has its own, because GitHub does not accept the same deploy key on two repositories. Today one app is marked: **CP Agentic MCP Playground**.

## Steps

You need administrator rights on the GitHub repository.

1. Run the installer once. It creates the key, skips the private app and installs all others. The summary says so:
   ```text
   CP Agentic MCP Playground skipped: this host cannot read the private repository ...
   ```
2. Show the public half of the key. The file also names the GitHub page where it belongs.
   ```bash
   sudo cat /etc/dokploy-ai/deploy-keys/cp-agentic-mcp-playground.pub
   ```
3. Open that page, paste the line that starts with `ssh-`, leave **Allow write access** off, and save. The key can then read the repository but not change it.
4. Run the installer again with `--update`. It tests the key and installs the app. [Read what an update does](update-and-reinstall.md#update-a-running-host) first.

## What happens to the keys

- The server creates a key once and uses it again on every run. Dokploy holds the same key under the name `deploy-key-<app>`.
- The folder `/etc/dokploy-ai/deploy-keys/` holds both halves. Only root can read the private half. If you pass `--store`, the folder is next to that file instead.
- An uninstall keeps the keys, unless you add `--purge-secrets`.
- While a key does not work, an app that is already installed is left running, also with `--wipe`. `--clean` and `--uninstall` do delete it.

If a key is refused, see [Private app skipped](operations.md#private-app-skipped-deploy-key-missing).

## Add your own private app

The one-line command resets `/opt/ubuntu-dokploy-ai` to the published version, so make the change in your own copy or fork and run `install.sh` from there.

Add the app to `automation/dokploy_config.json`, with `"private": true` and a GitHub address. This is the smallest entry; the values are examples:

```json
{
  "name": "My App",
  "repo": "git@github.com:my-account/my-app.git",
  "private": true,
  "domain": "myapp.{{DOMAIN}}",
  "service": "web",
  "port": 8080
}
```

`service` and `port` are the name and the inner port of the service in the app's compose file, the file that tells Docker how to run it. Without `branch` the installer uses `main`, and without `composePath` it uses `./docker-compose.yml`. Then follow the steps above.

## Script Builder

Script Builder has an SSH address but no `"private": true`, so the installer skips it. There are two ways to install it:

- Add `"private": true` to its entry in your own copy, then follow the steps above.
- Add the server's own public key (`sudo cat /root/.ssh/id_rsa.pub`) to the repository on GitHub, then run the installer with `ALLOW_SSH_REPOS=1`:
  ```bash
  sudo ALLOW_SSH_REPOS=1 bash /opt/ubuntu-dokploy-ai/install.sh --update --domain example.com --answers /root/answers.env
  ```
  Add `--ingress tunnel` if the server uses the tunnel.

## Create the keys without installing anything

On a server where Dokploy already runs, this creates the keys and tests them, and changes no app:

```bash
cd /opt/ubuntu-dokploy-ai
sudo python3 automation/dokploy_automate.py --keys-only \
  --url http://localhost:3000 --domain example.com \
  --email admin@example.com --password "<Dokploy password>" \
  --config automation/dokploy_config.json \
  --ssh-private /root/.ssh/id_rsa --ssh-public /root/.ssh/id_rsa.pub
```

With `--checkout "<app>=<folder>"` it also downloads that app's repository. The installer uses this to keep a reference copy of CP Agentic MCP Playground in `/opt/cp-agentic-mcp-playground`. The running app does not use that copy.

[Back to the README](../README.md)
