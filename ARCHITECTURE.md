# Architecture & Hosting Guide: Connecting MCP to OpenAI / ChatGPT

## 1. Recommended Hosting Architecture

For a production OpenAI / ChatGPT Assistant connected to internal business systems (documents, CRM/DB, Calendar/Email), **Streamable HTTP MCP behind TLS + OAuth/Bearer Auth** is the cleanest, lowest-maintenance pattern:

| Hosting Option | Best For | Monthly Cost | Security & Reliability Notes |
| :--- | :--- | :--- | :--- |
| **Fly.io / Railway (Recommended)** | FastAPI Python MCP Server + Postgres/SQLite volume | \$5–\$15/mo | Zero cold-start timeouts, easy Docker deploy, native TLS, private networking to DB |
| **Cloudflare Workers** | Ultra-low-latency edge MCP proxy (TypeScript) | \$0–\$5/mo | Built-in Cloudflare Access / OAuth 2.1, ideal if backend APIs are already HTTP |
| **Self-Hosted VPS + Caddy** | Strict data residency / on-prem databases | \$6–\$20/mo | Full network isolation, automatic HTTPS via Caddy, VPN/Tailscale to internal DB |

## 2. Security Checklist Implemented in This Demo
- **Transport:** HTTPS-only in production; constant-time Bearer token validation (`hmac.compare_digest`) or OAuth 2.1 PKCE for ChatGPT Connectors.
- **Least Privilege:** Read tools (`search_documents`, `list_crm_records`) separated from write tools (`upsert_crm_record`, `schedule_calendar_event`) so human confirmation gates can be enforced on mutating calls.
- **Zero Secret Leakage:** All keys (`OPENAI_API_KEY`, `MCP_AUTH_TOKEN`, `GOOGLE_CALENDAR_CREDENTIALS`) injected strictly via environment variables / secret manager.

## 3. Environment Variables
```env
MCP_AUTH_TOKEN=replace-with-32-byte-random-secret
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4.1-mini
```

## 4. Quick Start & Verification
```bash
pip install fastapi uvicorn httpx pytest
pytest test_bridge.py -v
uvicorn openai_mcp_bridge:app --host 0.0.0.0 --port 8000
```
