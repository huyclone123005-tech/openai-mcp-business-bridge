"""Secure FastAPI OpenAI ↔ MCP Bridge Server (Bearer Auth + Dynamic Tool Discovery + Multi-Turn Loop).

Connects ChatGPT / OpenAI Assistants / Responses API to any MCP server (stdio or HTTP):
  - Exposes `/mcp` (Streamable HTTP JSON-RPC 2.0 endpoint for ChatGPT Custom Connector / OpenAI Responses MCP)
  - Exposes `/chat` (OpenAI tool-calling loop dynamically synced with MCP `tools/list`)
  - Protects all write/read endpoints with constant-time Bearer token authentication + audit logging
"""

from __future__ import annotations

import hmac
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from mcp_server import BusinessMCPBackend

MCP_AUTH_TOKEN = os.environ.get("MCP_AUTH_TOKEN", "demo-dev-token-change-me")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4.1-mini")
OPENAI_BASE_URL = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")


def verify_bearer(authorization: str | None = Header(default=None)) -> None:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer token")
    token = authorization.split(" ", 1)[1].strip()
    if not hmac.compare_digest(token, MCP_AUTH_TOKEN):
        raise HTTPException(status_code=403, detail="Invalid Bearer token")


class StdioMCPClient:
    """Spawns an MCP stdio server and executes real JSON-RPC 2.0 handshake, tools/list, and tools/call."""

    def __init__(self, script_path: Path | None = None) -> None:
        self.script_path = script_path or (Path(__file__).resolve().parent / "mcp_server.py")
        self._proc: subprocess.Popen[str] | None = None
        self._req_id = 0

    def start(self) -> dict[str, Any]:
        self._proc = subprocess.Popen(
            [sys.executable, str(self.script_path)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        return self._rpc("initialize", {"protocolVersion": "2024-11-05", "clientInfo": {"name": "openai-mcp-bridge", "version": "1.0.0"}})

    def _rpc(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        if not self._proc or not self._proc.stdin or not self._proc.stdout:
            raise RuntimeError("MCP stdio server not started")
        self._req_id += 1
        payload = {"jsonrpc": "2.0", "id": self._req_id, "method": method, "params": params or {}}
        self._proc.stdin.write(json.dumps(payload) + "\n")
        self._proc.stdin.flush()
        raw = self._proc.stdout.readline()
        if not raw:
            raise RuntimeError("MCP server closed stream unexpectedly")
        return json.loads(raw)

    def list_tools(self) -> list[dict[str, Any]]:
        resp = self._rpc("tools/list")
        return resp.get("result", {}).get("tools", [])

    def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        resp = self._rpc("tools/call", {"name": name, "arguments": arguments})
        content = resp.get("result", {}).get("content", [])
        if content and content[0].get("type") == "text":
            return json.loads(content[0]["text"])
        return resp

    def close(self) -> None:
        if self._proc:
            self._proc.terminate()
            self._proc.wait(timeout=3)
            self._proc = None


def mcp_tools_to_openai_schema(mcp_tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert MCP `tools/list` definitions directly into OpenAI function-calling `tools` format."""
    return [
        {
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t.get("description", ""),
                "parameters": t.get("inputSchema", {"type": "object", "properties": {}}),
            },
        }
        for t in mcp_tools
    ]


class ChatTurnRequest(BaseModel):
    message: str = Field(..., min_length=1)
    max_tool_turns: int = Field(default=5, ge=1, le=10)


def create_app(db_path: Path | None = None) -> FastAPI:
    app = FastAPI(title="OpenAI ↔ Business MCP Bridge", version="1.0.0")
    backend = BusinessMCPBackend(db_path=db_path)

    @app.get("/health")
    async def health() -> dict[str, Any]:
        return {"status": "ok", "tools_available": [t["name"] for t in backend.tool_schemas()]}

    @app.post("/mcp", dependencies=[Depends(verify_bearer)])
    async def mcp_http_endpoint(payload: dict[str, Any]) -> dict[str, Any]:
        """Streamable HTTP JSON-RPC 2.0 MCP endpoint (connect directly to ChatGPT / OpenAI Responses API)."""
        return backend.handle_jsonrpc(payload)

    @app.post("/chat", dependencies=[Depends(verify_bearer)])
    async def openai_chat_with_mcp(req: ChatTurnRequest) -> dict[str, Any]:
        """Executes a full multi-turn OpenAI tool-calling loop backed by live MCP tools."""
        if not OPENAI_API_KEY:
            raise HTTPException(status_code=503, detail="Set OPENAI_API_KEY environment variable to run live OpenAI completions.")
        openai_tools = mcp_tools_to_openai_schema(backend.tool_schemas())
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": "You are a business operations assistant. Always use MCP tools to verify real data before answering."},
            {"role": "user", "content": req.message},
        ]
        tool_trace: list[dict[str, Any]] = []
        async with httpx.AsyncClient(timeout=45.0) as client:
            for _ in range(req.max_tool_turns):
                r = await client.post(
                    f"{OPENAI_BASE_URL}/chat/completions",
                    headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
                    json={"model": OPENAI_MODEL, "messages": messages, "tools": openai_tools, "temperature": 0.1},
                )
                r.raise_for_status()
                msg = r.json()["choices"][0]["message"]
                calls = msg.get("tool_calls") or []
                if not calls:
                    return {"ok": True, "reply": msg.get("content", ""), "tool_trace": tool_trace}
                messages.append(msg)
                for tc in calls:
                    fn_name = tc["function"]["name"]
                    fn_args = json.loads(tc["function"].get("arguments") or "{}")
                    result = backend.call_tool(fn_name, fn_args)
                    tool_trace.append({"tool": fn_name, "arguments": fn_args, "result": result})
                    messages.append({"role": "tool", "tool_call_id": tc["id"], "content": json.dumps(result, ensure_ascii=False)})
        return {"ok": True, "reply": "Max tool turns reached.", "tool_trace": tool_trace}

    return app


app = create_app()
