"""End-to-end automated verification for Business MCP Server & OpenAI Bridge."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from mcp_server import BusinessMCPBackend
from openai_mcp_bridge import MCP_AUTH_TOKEN, StdioMCPClient, create_app, mcp_tools_to_openai_schema


def test_stdio_mcp_jsonrpc_handshake_and_tools(tmp_path: Path) -> None:
    client = StdioMCPClient()
    init = client.start()
    try:
        assert init["result"]["serverInfo"]["name"] == "business-ops-mcp"
        tools = client.list_tools()
        names = {t["name"] for t in tools}
        assert {"search_documents", "upsert_crm_record", "list_crm_records", "schedule_calendar_event"} <= names

        # Convert MCP tools cleanly to OpenAI schema format
        oai_tools = mcp_tools_to_openai_schema(tools)
        assert len(oai_tools) == len(tools)
        assert all(t["type"] == "function" and "parameters" in t["function"] for t in oai_tools)

        # Call live document search over stdio JSON-RPC
        res = client.call_tool("search_documents", {"query": "SLA"})
        assert res["ok"] is True
        assert any("99.95%" in m["content"] for m in res["matches"])
    finally:
        client.close()


def test_http_mcp_bearer_auth_and_crm_calendar_actions(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "test_ops.db")
    tc = TestClient(app)

    # Reject missing / invalid Bearer auth
    assert tc.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).status_code == 401
    assert tc.post("/mcp", headers={"Authorization": "Bearer wrong"}, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).status_code == 403

    headers = {"Authorization": f"Bearer {MCP_AUTH_TOKEN}"}

    # 1. Create CRM record via MCP HTTP JSON-RPC
    r_crm = tc.post(
        "/mcp",
        headers=headers,
        json={
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "upsert_crm_record",
                "arguments": {
                    "record_id": "crm_acme_01",
                    "company": "Acme Corp",
                    "contact_email": "ops@acme.com",
                    "stage": "PROPOSAL",
                    "value_usd": 4500,
                    "notes": "Requested MCP + OpenAI pilot",
                },
            },
        },
    )
    assert r_crm.status_code == 200
    assert r_crm.json()["result"]["isError"] is False

    # 2. Schedule calendar follow-up
    r_cal = tc.post(
        "/mcp",
        headers=headers,
        json={
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "schedule_calendar_event",
                "arguments": {
                    "event_id": "evt_kickoff_01",
                    "title": "MCP Architecture Kickoff",
                    "start_iso": "2026-12-16T15:00:00Z",
                    "attendees": ["ops@acme.com"],
                },
            },
        },
    )
    assert r_cal.status_code == 200
    assert r_cal.json()["result"]["isError"] is False

    # 3. Verify persistence in backend
    backend = BusinessMCPBackend(db_path=tmp_path / "test_ops.db")
    listed = backend.call_tool("list_crm_records", {"stage": "PROPOSAL"})
    assert len(listed["records"]) == 1
    assert listed["records"][0]["company"] == "Acme Corp"
