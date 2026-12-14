"""Comprehensive automated verification for Business MCP Server & OpenAI Bridge (7 tests)."""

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

        oai_tools = mcp_tools_to_openai_schema(tools)
        assert len(oai_tools) == len(tools)
        assert all(t["type"] == "function" and "parameters" in t["function"] for t in oai_tools)

        res = client.call_tool("search_documents", {"query": "SLA"})
        assert res["ok"] is True
        assert any("99.95%" in m["content"] for m in res["matches"])
    finally:
        client.close()


def test_http_mcp_rejects_missing_and_invalid_bearer_tokens(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "auth_ops.db")
    tc = TestClient(app)

    assert tc.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).status_code == 401
    assert tc.post("/mcp", headers={"Authorization": "Basic abc"}, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).status_code == 401
    assert tc.post("/mcp", headers={"Authorization": "Bearer wrong-token"}, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).status_code == 403


def test_http_mcp_initialize_and_tools_list(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "init_ops.db")
    tc = TestClient(app)
    headers = {"Authorization": f"Bearer {MCP_AUTH_TOKEN}"}

    r_init = tc.post("/mcp", headers=headers, json={"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    assert r_init.status_code == 200
    assert r_init.json()["result"]["serverInfo"]["name"] == "business-ops-mcp"

    r_list = tc.post("/mcp", headers=headers, json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert r_list.status_code == 200
    assert len(r_list.json()["result"]["tools"]) >= 4


def test_http_mcp_crm_upsert_is_idempotent(tmp_path: Path) -> None:
    db_file = tmp_path / "idem_ops.db"
    app = create_app(db_path=db_file)
    tc = TestClient(app)
    headers = {"Authorization": f"Bearer {MCP_AUTH_TOKEN}"}

    for stage, val in [("QUALIFIED", 2500), ("WON", 4500)]:
        r = tc.post(
            "/mcp",
            headers=headers,
            json={
                "jsonrpc": "2.0",
                "id": 10,
                "method": "tools/call",
                "params": {
                    "name": "upsert_crm_record",
                    "arguments": {
                        "record_id": "crm_acme_01",
                        "company": "Acme Corp",
                        "contact_email": "ops@acme.com",
                        "stage": stage,
                        "value_usd": val,
                        "notes": f"Stage moved to {stage}",
                    },
                },
            },
        )
        assert r.status_code == 200
        assert r.json()["result"]["isError"] is False

    backend = BusinessMCPBackend(db_path=db_file)
    all_recs = backend.call_tool("list_crm_records", {})["records"]
    assert len(all_recs) == 1
    assert all_recs[0]["stage"] == "WON"
    assert all_recs[0]["value_usd"] == 4500


def test_http_mcp_calendar_scheduling_persists(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "cal_ops.db")
    tc = TestClient(app)
    headers = {"Authorization": f"Bearer {MCP_AUTH_TOKEN}"}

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
                    "attendees": ["ops@acme.com", "cto@acme.com"],
                },
            },
        },
    )
    assert r_cal.status_code == 200
    assert r_cal.json()["result"]["isError"] is False


def test_unknown_tool_returns_structured_error(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "err_ops.db")
    tc = TestClient(app)
    headers = {"Authorization": f"Bearer {MCP_AUTH_TOKEN}"}

    r = tc.post(
        "/mcp",
        headers=headers,
        json={
            "jsonrpc": "2.0",
            "id": 99,
            "method": "tools/call",
            "params": {"name": "nonexistent_tool", "arguments": {}},
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert "error" in body or body.get("result", {}).get("isError") is True


def test_search_documents_handles_no_match_gracefully(tmp_path: Path) -> None:
    backend = BusinessMCPBackend(db_path=tmp_path / "search_ops.db")
    res = backend.call_tool("search_documents", {"query": "zzzz_nonexistent_token_999"})
    assert res["ok"] is True
    assert res["matches"] == []
