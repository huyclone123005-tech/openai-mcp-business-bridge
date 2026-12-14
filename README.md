# OpenAI ↔ Business MCP Bridge

Production-grade **Model Context Protocol (MCP) JSON-RPC 2.0 Server** + **FastAPI OpenAI Bridge** connecting ChatGPT / OpenAI / Claude assistants securely to internal business documents, CRM records, and calendar scheduling.

## Architecture

```mermaid
flowchart LR
    Client["OpenAI / Claude / Custom Chat UI"] -->|"Bearer Auth (hmac.compare_digest)"| Bridge["FastAPI MCP Bridge (/mcp)"]
    Bridge -->|"JSON-RPC 2.0 (stdio or HTTP)"| Server["BusinessMCPBackend"]
    Server --> Docs["Document Search (SQLite/Postgres)"]
    Server --> CRM["Idempotent CRM Upsert & Query"]
    Server --> Cal["Calendar Event Scheduler"]
```

## Included Capabilities (7/7 `pytest` Verified)

| Tool / Component | Capability | Security & Reliability |
|---|---|---|
| `initialize` & `tools/list` | Standard MCP handshake + dynamic OpenAI function-schema converter | Strict JSON-RPC 2.0 framing |
| `search_documents` | Fast internal knowledge/SLA lookup | Clean empty-match handling |
| `upsert_crm_record` | Create or update customer deal records | Idempotent upsert by `record_id` |
| `list_crm_records` | Filter pipeline by stage | Typed SQLite persistence |
| `schedule_calendar_event` | Book meetings with attendee list | Structured ISO-8601 payloads |
| `/mcp` HTTP Endpoint | Streamable HTTP MCP transport | Constant-time Bearer token auth (`401`/`403`) |

## Quickstart & Automated Verification

```bash
pip install -r requirements.txt
pytest test_bridge.py -v
```

### Run via Docker
```bash
docker build -t openai-mcp-bridge .
docker run -p 8000:8000 --env-file .env.example openai-mcp-bridge
```

See [`ARCHITECTURE.md`](./ARCHITECTURE.md) for hosting comparison (Fly.io / Railway / Cloudflare Workers) and production secret rotation.

---

## Commercial Starter Kit & Fast Custom Deployment (24h Turnaround)

- **Live Portfolio & Interactive Demo:** https://huyclone123005-tech.github.io/
- **All-in-One Commercial Starter Kit ($25 USD, Agency License, 28/28 `pytest` PASSED):**  
  https://huyclone.gumroad.com/l/sixskt
- **Hire Dinh Huy for Custom MCP / OAuth 2.0 / OpenAI Deployment:**  
  - Freelancer: https://www.freelancer.com/u/hykalzik  
  - Direct Email / PayPal: `huyfa0952@gmail.com`  
  - EVM (Base / Polygon / Arbitrum / ETH): `0x8C2c97795aaBbf63839d5C155b2C754db46D2ff6`
