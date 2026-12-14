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
