# OpenAI ↔ Business MCP Bridge

Production-ready **Model Context Protocol (MCP)** server + **FastAPI OpenAI Bridge** connecting ChatGPT / OpenAI assistants securely to internal business documents, CRM records, and external services (Calendar/Email).

## Included Capabilities (Verified with `pytest`)
- **MCP JSON-RPC 2.0 Server (`mcp_server.py`):** Speaks standard `initialize`, `tools/list`, and `tools/call` over both `stdio` and Streamable HTTP.
- **Document & Database Lookup:** `search_documents` & `list_crm_records` backed by SQLite (swappable to Postgres/Notion/Google Drive).
- **Business Write Actions:** Idempotent `upsert_crm_record` and `schedule_calendar_event` with structured responses.
- **Security & Auth (`openai_mcp_bridge.py`):** Constant-time Bearer token authentication (`hmac.compare_digest`), dynamic MCP-to-OpenAI tool schema conversion, and multi-turn tool execution loop.
- **Hosting & Operations Guide:** See [`ARCHITECTURE.md`](./ARCHITECTURE.md) for Fly.io / Railway / Cloudflare Workers comparison and production secret management.

## Run Tests
```bash
pip install fastapi uvicorn httpx pytest
pytest test_bridge.py -v
```
---

## Commercial Starter Kit & Fast Custom Deployment (24h Turnaround)

- **All-in-One Commercial Bundle ($25 USD, Agency License, 5/5 `pytest` PASSED):**  
  Get all 4 production Python engines (`OpenAI <-> MCP Bridge`, `29-Op Gmail Automation MCP`, `AI Marketing Intelligence`, `BPO Document Agent`) with `.env.example`, unified test runner, and commercial usage rights:  
  https://huyclone.gumroad.com/l/sixskt
- **Need custom integration, OAuth 2.0 setup, or a $25–$75 quick-fix delivered in 24h?**  
  - Freelancer: https://www.freelancer.com/u/hykalzik  
  - Direct Contact / PayPal Business: `huyfa0952@gmail.com`  
  - EVM Receive-Only (Base / Polygon / Arbitrum / ETH): `0x8C2c97795aaBbf63839d5C155b2C754db46D2ff6`
