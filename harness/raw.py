"""Raw AgntID runtime client: keeps every platform field so decisions can be logged.

The public SDK strips `__agntid_*` fields before handing results to a model. A test
harness needs exactly those fields, so this talks MCP to the runtime directly and
uses the same three control tools the SDK uses (task open / tool call / task close).
"""
from __future__ import annotations

import json
import os
import uuid
import warnings
from typing import Any

warnings.filterwarnings("ignore")
from fastmcp import Client  # noqa: E402

MCP_URL = os.environ.get("AGNTID_MCP_URL", "http://localhost:8082/mcp")
CONTROL_TOOLS = {
    "agntid_task_open", "agntid_task_close", "agntid_delegation_open",
    "agntid_delegation_close", "agntid_action_update",
}


def _payload(res: Any) -> dict[str, Any]:
    """Flatten a fastmcp CallToolResult into plain JSON."""
    out: dict[str, Any] = {"is_error": bool(getattr(res, "is_error", False))}
    sc = getattr(res, "structured_content", None)
    if sc is not None:
        out["structured"] = sc
    texts = []
    for block in getattr(res, "content", None) or []:
        t = getattr(block, "text", None)
        if isinstance(t, str):
            try:
                texts.append(json.loads(t))
            except ValueError:
                texts.append(t)
    if texts:
        out["content"] = texts
    return out


class Runtime:
    def __init__(self, url: str = MCP_URL):
        self.url = url
        self.client = Client(url, auth=os.environ.get("AGNTID_BEARER") or None)   # set only when the runtime requires OAuth

    async def __aenter__(self):
        await self.client.__aenter__()
        return self

    async def __aexit__(self, *exc):
        await self.client.__aexit__(*exc)

    async def tools(self) -> list[Any]:
        return [t for t in await self.client.list_tools() if t.name not in CONTROL_TOOLS]

    async def call_raw(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        try:
            res = await self.client.call_tool(name, args, raise_on_error=False)
            return _payload(res)
        except Exception as e:  # transport or protocol error
            return {"is_error": True, "exception": f"{type(e).__name__}: {e}"}

    async def open_task(self, prompt: str, agent_id: str, user_id: str, task_id: str | None = None) -> tuple[str, dict[str, Any]]:
        task_id = task_id or str(uuid.uuid4())   # the SDK generates a UUID; a model that opens its own task picks a name
        res = await self.call_raw("agntid_task_open", {
            "task_id": task_id, "agent_id": agent_id, "user_id": user_id, "prompt": prompt,
        })
        return task_id, res

    async def close_task(self, task_id: str) -> dict[str, Any]:
        return await self.call_raw("agntid_task_close", {"task_id": task_id})

    async def call(self, task_id: str | None, name: str, args: dict[str, Any]) -> dict[str, Any]:
        a = dict(args)
        if task_id is not None:
            a["agntid_task_id"] = task_id
        return await self.call_raw(name, a)
