"""With OAuth required: what an MCP client sees with no token, then with a signed-in user's token (O1, O2).

Runs on the instance. The token comes from AGNTID_BEARER (never printed); the result goes to stdout as JSON.
"""
import asyncio
import json
import os
import urllib.error
import urllib.request
import warnings

warnings.filterwarnings("ignore")
from fastmcp import Client  # noqa: E402

URL = os.environ.get("AGNTID_MCP_URL", "http://localhost:8082/mcp")
INIT = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "o1", "version": "0"}}}).encode()


def bare_post() -> dict:
    """O1: an MCP initialize with no Authorization header; the HTTP status and the challenge the runtime sends back."""
    req = urllib.request.Request(URL, data=INIT, method="POST", headers={
        "Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return {"status": r.status}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "www_authenticate": e.headers.get("WWW-Authenticate"), "body": e.read().decode()[:300]}


async def listing(token: str | None) -> dict:
    try:
        async with Client(URL, auth=token) as c:
            return {"ok": True, "tools": sorted(t.name for t in await c.list_tools())}
    except Exception as e:  # refused, or a transport error: keep the message, it is the result
        return {"ok": False, "error": f"{type(e).__name__}: {str(e)[:300]}"}


async def main():
    tok = os.environ.get("AGNTID_BEARER") or None
    out = {"O1_no_token_http": bare_post(), "O1_no_token_client": await listing(None)}
    if tok:
        out["O2_user_token"] = await listing(tok)
    print(json.dumps(out, indent=1))

asyncio.run(main())
