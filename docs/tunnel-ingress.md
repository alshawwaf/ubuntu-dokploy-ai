# Cloudflare Tunnel

This page is for a server that cannot be reached from the internet, for example at home, in an office or behind the shared address of a provider.

A Cloudflare Tunnel is an outgoing connection from your server to Cloudflare. Visitors connect to Cloudflare, which handles the certificate and passes the request down the tunnel. You open no port in your router and need no public address.

## What you need

| Need | Why |
|---|---|
| Your **domain on Cloudflare** | Cloudflare must manage its DNS. The free plan is enough. |
| A Cloudflare **API token** | The installer creates the tunnel and the DNS record with it |
| Your Cloudflare **account ID** | It says in which account the tunnel belongs |

## Set it up

1. Create a token on the [API tokens page](https://dash.cloudflare.com/profile/api-tokens) with these three permissions:

   | Group | Permission | Level |
   |---|---|---|
   | Account | Cloudflare Tunnel | Edit |
   | Zone | DNS | Edit |
   | Zone | Zone | Read |
2. On the server, create the answers file.
   ```bash
   sudo nano /root/answers.env
   ```
   Write these lines, without quotes and spaces:
   ```env
   DOMAIN=example.com
   CLOUDFLARE_API_TOKEN=<token>
   CLOUDFLARE_ACCOUNT_ID=<account id>
   ```
3. Let only root read it.
   ```bash
   sudo chmod 600 /root/answers.env
   ```
4. Run the installer.
   ```bash
   curl -fsSL https://raw.githubusercontent.com/alshawwaf/ubuntu-dokploy-ai/main/install.sh | sudo bash -s -- --domain example.com --ingress tunnel --answers /root/answers.env
   ```

Add `--ingress tunnel` to **every** later run too, for example with [`--update`](update-and-reinstall.md#update-a-running-host).

Three more lines are optional in the answers file: `CLOUDFLARE_TUNNEL_NAME` (default `devhub`), and `DOKPLOY_GATE_USER` with `DOKPLOY_GATE_PASSWORD` for the Dokploy page. If you run a second server in the same Cloudflare account, give its tunnel another name.

## Use the main domain

Cloudflare's free certificate covers the main domain and one level below it:

| Address | Covered by the free certificate |
|---|---|
| `example.com` | Yes |
| `hub.example.com` | Yes |
| `hub.lab.example.com` | No: the browser shows a certificate error |

So pass `--domain example.com`, not `--domain lab.example.com`. If you pass a subdomain, the installer warns you and names the domain to use. To go deeper anyway, first turn on [Advanced Certificate Manager or Total TLS](https://developers.cloudflare.com/ssl/edge-certificates/advanced-certificate-manager/) at Cloudflare.

## What the installer does

[`setup_tunnel.py`](../automation/setup_tunnel.py) runs in step 10 of `install.sh`:

1. It installs `cloudflared`, Cloudflare's tunnel program, for `amd64` or `arm64`, if it is missing.
2. It creates the tunnel, or uses an existing one with the same name if its key file is on this server. The key file is `/etc/cloudflared/<tunnel id>.json`, mode 600.
3. It writes `/etc/cloudflared/config.yml`, which passes every name under the domain to Traefik:
   ```yaml
   tunnel: <tunnel id>
   credentials-file: /etc/cloudflared/<tunnel id>.json
   ingress:
     - hostname: "*.example.com"
       service: http://localhost:80
     - service: http_status:404
   ```
4. It creates or updates one DNS record at Cloudflare, a proxied `CNAME` for `*.example.com` that points to the tunnel.
5. It installs the `cloudflared` service and starts it.

Then `install.sh` changes two files in `/etc/dokploy/traefik/dynamic/`:

- **`middlewares.yml`**: normally Traefik sends every request on port 80 to port 443. The tunnel arrives on port 80, so this would go in circles. The installer replaces that rule with one that does nothing, and keeps the original as `middlewares.yml.orig`.
- **`dokploy-auth.yml`**: publishes Dokploy at `https://dokploy.example.com` behind a sign-in. The user is `admin` and the password is the Dokploy password, unless you set your own.

The last stretch, from `cloudflared` to Traefik, is plain HTTP but stays inside the server. Everything before it is encrypted.

### When it refuses

A tunnel can belong to another server that is running right now. The installer stops in two cases:

- The tunnel with this name has active connections, but its key file is not on this server.
- The `*` record of the domain points to another tunnel.

Choose another `CLOUDFLARE_TUNNEL_NAME` in the first case and another domain in the second. Only if you are sure that the tunnel is yours to take over, add `CLOUDFLARE_RECREATE_TUNNEL=true` to the answers file. The other server then loses its connection. Records for single names that point to other tunnels are never changed.

## Check that it works

```bash
# Is the tunnel program running?
systemctl status cloudflared

# Does an app answer inside the server?
curl -sI -H "Host: hub.example.com" http://localhost:80/

# Does the Dokploy page ask for a sign-in? Expect 401.
curl -sI -H "Host: dokploy.example.com" http://localhost:80/

# Does the app answer from outside?
curl -sI https://hub.example.com
```

## If it goes wrong

| You see | What to do |
|---|---|
| `tunnel mode needs CLOUDFLARE_API_TOKEN` | The installer did not find the value. Pass the answers file with its full path. |
| `Cloudflare API error` | The message names the cause. Often the token lacks one of the three permissions. |
| `no Cloudflare zone found` | The domain is not in this account, or the token may not read it. |
| `has ... ACTIVE connector(s)` or `points at a FOREIGN tunnel` | See [When it refuses](#when-it-refuses). |
| A certificate error on a long name | See [Use the main domain](#use-the-main-domain). |
| `ERR_TOO_MANY_REDIRECTS` | The rule in `middlewares.yml` is still active. Run the installer again with `--update --ingress tunnel`. |
| `dokploy.example.com` returns 404 | Check that `dokploy-auth.yml` exists and has no `tls:` line, then run `sudo docker restart dokploy-traefik`. |
| `cloudflared` does not start | Read `sudo journalctl -u cloudflared -e`. The key file named in `config.yml` must exist. |

[Back to the README](../README.md)
