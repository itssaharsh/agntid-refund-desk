"""Print the tool names the runtime currently exposes to an MCP client."""
import asyncio, sys
sys.path.insert(0, ".")
from harness.raw import Runtime

async def main():
    async with Runtime() as rt:
        names = sorted(t.name for t in await rt.tools())
        print(len(names), "visible:", ", ".join(names))

asyncio.run(main())
