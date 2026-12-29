import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any, Literal

from mcp.server.fastmcp import FastMCP

from .ticket import Ticket
from .tws import connect_and_stage

mcp = FastMCP(
    "Voice Order Drafts",
    instructions="Use the user's explicit terms. Ask for missing amounts, expiry or strikes. Preview by default. Never report execution, repeat a staging call or transmit an order.",
)
lock = asyncio.Lock()


async def paste(ticket):
    if sys.platform != "darwin":
        raise ValueError(
            "Automatic paste requires macOS. Copy the preview text into the order editor manually."
        )
    source = Path(__file__).with_name("Paste.swift")
    p = await asyncio.create_subprocess_exec(
        "/usr/bin/swift",
        str(source),
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    out, _ = await p.communicate(ticket.encode())
    if p.returncode:
        raise RuntimeError(
            "Paste helper unavailable. Inspect TOS before retrying. Check Xcode Command Line Tools and Accessibility."
        )
    return json.loads(out)


async def run(venue, t, mode):
    if mode not in ("preview", "stage"):
        raise ValueError("Unknown mode")
    result = {**t.summary(), "broker": venue, "status": "preview"}
    if venue == "schwab":
        result["text"] = t.tos()
    else:
        result["transmit"] = False
    if mode == "preview":
        return result
    if os.getenv("VOICE_ORDER_STAGE") != "1":
        raise ValueError(
            "Staging is disabled. Set VOICE_ORDER_STAGE=1 locally to enable it."
        )
    t.check_date()
    async with lock:
        try:
            extra = await (
                paste(t.tos()) if venue == "schwab" else connect_and_stage(t)
            )
        except (ValueError, RuntimeError) as exc:
            raise ValueError(str(exc)) from None
        except Exception:  # noqa: BLE001 - keep broker diagnostics out of the model context
            raise RuntimeError(
                "Client state uncertain. Inspect the desktop application. Do not retry automatically."
            ) from None
    return {**result, **extra}


@mcp.tool()
async def schwab_draft(
    ticket: Ticket, mode: Literal["preview", "stage"] = "preview"
) -> dict[str, Any]:
    """Build a BUY limit order for Charles Schwab thinkorswim. For ETFs use stock. Preview returns paste text. Only on explicit request, stage pastes into the empty macOS editor. Verify DAY manually. Never confirms or sends."""
    return await run("schwab", ticket, mode)


@mcp.tool()
async def ibkr_draft(
    ticket: Ticket, mode: Literal["preview", "stage"] = "preview"
) -> dict[str, Any]:
    """Build a BUY limit order for Interactive Brokers TWS. For ETFs use stock. For a same-day call debit spread use bull_call with an explicit US expiry. Stage only on explicit request. Always transmit=False. Inspect TWS; no retries."""
    return await run("ibkr", ticket, mode)


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "preview":
        t = Ticket.model_validate_json(Path(sys.argv[2]).read_text())
        print(
            json.dumps(
                {"schwab": t.tos(), "ibkr": {**t.summary(), "transmit": False}},
                indent=2,
            )
        )
    elif len(sys.argv) == 1:
        mcp.run(transport="stdio")
    else:
        raise SystemExit("Usage: voice-order-mcp [preview ticket.json]")


if __name__ == "__main__":
    main()
