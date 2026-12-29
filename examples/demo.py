"""Run both tools through MCP stdio. No broker connection."""

import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def demo():
    server = StdioServerParameters(
        command=sys.executable, args=["-m", "voice_order_mcp.server"]
    )
    async with stdio_client(server) as (r, w), ClientSession(r, w) as client:
        await client.initialize()
        names = [tool.name for tool in (await client.list_tools()).tools]
        print("MCP tools  ›  " + "   ".join(names))
        for name, example in [
            ("schwab_draft", "call"),
            ("schwab_draft", "etf"),
            ("ibkr_draft", "spread"),
        ]:
            ticket = json.loads(Path(__file__).with_name(example + ".json").read_text())
            result = await client.call_tool(name, {"ticket": ticket, "mode": "preview"})
            if result.isError:
                raise RuntimeError(result.content[0].text)
            data = result.structuredContent
            print(f"\n{name}  /  {example}.json  /  {data['status']}")
            if name == "schwab_draft":
                print(data["text"])
            else:
                print(
                    f"{data['symbol']}   {data['expiry']}   {data['strategy']}  × {data['quantity']}"
                )
                for leg in data["legs"]:
                    print(
                        f"  {leg['action']:4}  {leg['ratio']}   {leg['strike']:g} {leg['right']}"
                    )
                print(
                    f"LMT {data['limit']}   {data['tif']}   transmit = {data['transmit']}"
                )
        print("\nOffline preview only. No broker connected.")


if __name__ == "__main__":
    asyncio.run(demo())
