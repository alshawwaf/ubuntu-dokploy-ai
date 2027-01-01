# Configuration

This page is for anyone who wants to give the suite its own API keys, passwords or AI models.

## The answers file

The installer needs only a domain. Everything else you may want to set goes into one text file, the answers file. Create it on the server:

```bash
sudo nano /root/answers.env
```

Write one `NAME=value` per line, without quotes and without spaces. The full list is in [`answers.env.example`](../answers.env.example).

```env
DOMAIN=example.com
AZURE_OPENAI_API_KEY=<key>
AZURE_OPENAI_ENDPOINT=<endpoint>
AZURE_OPENAI_DEPLOYMENT=<deployment name>
```

Then make it readable by root only, and pass it with `--answers`:

```bash
sudo chmod 600 /root/answers.env
```

> [!IMPORTANT]
> **Pass the same file on every run, also with `--update`.** The installer does not store your own keys. A run without the file writes the settings of every app again with empty or example values, and the integrations that used your keys stop working.

Use a full path such as `/root/answers.env`. The installer changes to its own folder before it reads most of the file, so a short name such as `answers.env` is looked up there (`/opt/ubuntu-dokploy-ai` for the one-line command).

## What you can set

A key you leave out switches off only that integration. The run lists the keys it did not get, and warns about names it does not know.

| Key | Used for |
|---|---|
| `DOMAIN` | The domain, if you do not pass `--domain` |
| `LAB_CIDRS` | Networks that may reach [ports besides 80 and 443](security.md#app-ports-for-the-lab-network) |
| `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID` | Required in [tunnel mode](tunnel-ingress.md) |
| `CLOUDFLARE_TUNNEL_NAME`, `CLOUDFLARE_RECREATE_TUNNEL` | Name of the tunnel (default `devhub`); take over a tunnel that is in use |
| `DOKPLOY_GATE_USER`, `DOKPLOY_GATE_PASSWORD` | Sign-in in front of `dokploy.example.com` in tunnel mode (default `admin` and the Dokploy password) |
| `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_DEPLOYMENT` | Azure OpenAI, the default model of the n8n agents. Set all three. |
| `OPENAI_API_KEY`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY` | Other AI providers. OpenClaw uses the OpenAI key. |
| `LAKERA_API_KEY`, `LAKERA_PROJECT_ID` | Lakera for the n8n agents |
| `DEMO_API_KEY`, `DEMO_PROJECT_ID` | Lakera Guard for the AI Guardrails Playground |
| `AZURE_CONTENT_SAFETY_KEY`, `AZURE_CONTENT_SAFETY_ENDPOINT` | Azure AI Content Safety for the AI Guardrails Playground |
| `MANAGEMENT_HOST`, `MANAGEMENT_API_KEY`, `SMS_API_KEY` | Check Point management server |
| `TE_API_KEY`, `REPUTATION_API_KEY` | Threat Emulation and Reputation services |
| `GAIA_GATEWAY_IP`, `GAIA_GATEWAY_PORT`, `GAIA_USERNAME`, `GAIA_PASSWORD` | One Gaia gateway for the Gaia agent (port default 443) |
| `SPARK_MGMT_CLIENT_ID`, `SPARK_MGMT_SECRET_KEY`, `SPARK_MGMT_REGION`, `SPARK_MGMT_INFINITY_PORTAL_URL` | Spark Management |
| `HARMONY_SASE_API_KEY`, `HARMONY_SASE_MANAGEMENT_HOST`, `HARMONY_SASE_REGION` | Harmony SASE |
| `DOC_CLIENT_ID`, `DOC_SECRET_KEY`, `DOC_REGION` | Product documentation service |
| `IPS_CLIENT_ID`, `IPS_ACCESS_KEY`, `IPS_AUTH_URL`, `IPS_SERVICE_URL` | IPS service of Infinity Portal |
| `QDRANT_API_KEY` | Qdrant, the vector database of the agent stack |
| `VSPHERE_HOST`, `VSPHERE_USER`, `VSPHERE_PASSWORD` | vSphere, so the Training Portal can create lab machines |
| `COMPOSE_PROFILES` | Groups of services in the agent stack. Default `cpu`; `cpu,security-lab` adds the security lab. |

The MCP keys above serve the CP Agentic MCP Playground. MCP, the Model Context Protocol, is how an AI agent calls a tool.

## Where the passwords come from

| Kind | Examples | What happens |
|---|---|---|
| **Generated** | Database passwords, encryption keys, admin passwords | Created once, kept in `/etc/dokploy-ai/secrets.env` (mode 600) and used again on every run |
| **Yours** | The keys in the table above | Read from the answers file or the environment on each run, not stored |
| **Derived** | Addresses such as `https://hub.example.com` | Built from the domain |

If you write a generated name such as `POSTGRES_PASSWORD` into the answers file, your value wins and replaces the stored one. Do not do that on a running server: the database still has the old password.

The installer writes the finished settings files to `automation/envs/` in its own folder. Git ignores them, so they are not committed by accident.

### The Dokploy sign-in

The e-mail is `admin@<domain>` and the password is generated. To choose your own, pass `--admin-email` and `--admin-password`, or set `DOKPLOY_ADMIN_EMAIL` and `DOKPLOY_ADMIN_PASSWORD` in the environment. The installer does not read these two from the answers file.

If you changed either in Dokploy itself, pass the current values on the next run, otherwise the installer cannot sign in. Show the stored password:

```bash
sudo awk -F= '/^DOKPLOY_ADMIN_PASSWORD=/{print $2}' /etc/dokploy-ai/secrets.env
```

## AI models

Ollama runs AI models on the server itself. The list to download is `OLLAMA_MODELS` in [`.env_agentic.example`](../automation/envs/.env_agentic.example):

| Model | Used for |
|---|---|
| `gemma4:e2b` | Chat, and the default of Open WebUI (`OPEN_WEBUI_DEFAULT_MODELS`) |
| `qwen3.5:4b` | Calling tools |
| `nomic-embed-text` | Searching in documents (embeddings) |

A longer list stands in the same file as a comment. Each extra model takes several gigabytes, and a full disk stops Dokploy. `OLLAMA_MAX_LOADED_MODELS=2` keeps at most two models in memory at once.

To add one model on a running server, pull it directly: see [Ollama model management](operations.md#ollama-model-management).

To change the list itself, work in your own copy. The one-line command resets `/opt/ubuntu-dokploy-ai` to the published version, and every run writes `.env_agentic` again from the `.example` file.

```bash
git clone https://github.com/alshawwaf/ubuntu-dokploy-ai.git my-dokploy-ai
cd my-dokploy-ai
nano automation/envs/.env_agentic.example
sudo bash install.sh --update --domain example.com --answers /root/answers.env
```

Add `--ingress tunnel` if the server uses the tunnel.

[Back to the README](../README.md)
