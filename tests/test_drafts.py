import asyncio
import json
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import ib_async as lib
import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from voice_order_mcp import server, tws
from voice_order_mcp.ticket import Ticket

ROOT = Path(__file__).parents[1]
sample = json.loads((ROOT / "examples/spread.json").read_text())
future = {**sample, "expiry": str(date.today() + timedelta(days=10))}


def test_examples():
    assert (
        Ticket(**sample).tos()
        == "BUY +1 VERTICAL SPY 100 (Weeklys) 30 DEC 26 600/605 CALL @1.20 LMT"
    )
    assert (
        Ticket(**json.loads((ROOT / "examples/etf.json").read_text())).tos()
        == "BUY +2 TQQQ @40.00 LMT"
    )
    assert (
        "605/600 PUT"
        in Ticket(
            **{
                **sample,
                "strategy": "bear_put",
                "long_strike": 605,
                "short_strike": 600,
            }
        ).tos()
    )


@pytest.mark.parametrize(
    "bad",
    [
        {"symbol": "SPY\nSELL"},
        {"quantity": 0},
        {"quantity": True},
        {"limit": "0.001"},
        {"transmit": True},
        {"orderId": 7},
        {"expiry": None},
        {"short_strike": None},
        {"short_strike": 595},
        {"limit": 5},
        {"strategy": "stock"},
        {"strategy": "call"},
        {"strategy": "bear_put"},
        {"symbol": "spy"},
        {"limit": "NaN"},
    ],
)
def test_invalid(bad):
    with pytest.raises(ValueError):
        Ticket(**{**sample, **bad})


def test_preview_only(monkeypatch):
    monkeypatch.delenv("VOICE_ORDER_STAGE", raising=False)
    for func in (server.schwab_draft, server.ibkr_draft):
        t = Ticket(**future)
        assert asyncio.run(func(t))["status"] == "preview"
        with pytest.raises(ValueError):
            asyncio.run(func(t, "stage"))


class Fake:
    def __init__(self):
        self.errorEvent = lib.Event("error")
        self.calls = []

    def managedAccounts(self):
        return ["DEMO"]

    async def qualifyContractsAsync(self, *legs):
        for i, leg in enumerate(legs):
            leg.conId = i + 10
        return legs

    def placeOrder(self, c, o):
        self.calls.append((c, o))


@pytest.mark.parametrize("name", ["etf", "call", "spread"])
def test_fake_tws(name):
    ib = Fake()
    d = json.loads((ROOT / f"examples/{name}.json").read_text())
    if d.get("expiry"):
        d["expiry"] = future["expiry"]
    result = asyncio.run(tws.stage(Ticket(**d), ib, lib))
    assert result["status"] == "check_tws"
    [(c, o)] = ib.calls
    assert (
        o.transmit is False
        and not o.whatIf
        and o.orderType == "LMT"
        and o.tif == "DAY"
        and o.action == "BUY"
    )
    if name == "spread":
        assert c.secType == "BAG"
        assert [(l.action, l.ratio, l.conId) for l in c.comboLegs] == [
            ("BUY", 1, 10),
            ("SELL", 1, 11),
        ]
    else:
        assert c.secType == ("STK" if name == "etf" else "OPT")


def test_ambiguous_accounts():
    ib = Fake()
    ib.managedAccounts = lambda: ["A", "B"]
    with pytest.raises(ValueError):
        asyncio.run(tws.stage(Ticket(**future), ib, lib))
    assert not ib.calls


def test_protocol():
    async def run():
        async with stdio_client(
            StdioServerParameters(
                command=sys.executable, args=["-m", "voice_order_mcp.server"]
            )
        ) as (r, w), ClientSession(r, w) as client:
            await client.initialize()
            tools = (await client.list_tools()).tools
            assert {t.name for t in tools} == {"schwab_draft", "ibkr_draft"}
            for t in tools:
                result = await client.call_tool(t.name, {"ticket": sample})
                assert not result.isError
                assert result.structuredContent["status"] == "preview"
                bad = await client.call_tool(
                    t.name, {"ticket": {**sample, "transmit": True}}
                )
                assert bad.isError

    asyncio.run(run())


@pytest.mark.skipif(sys.platform != "darwin", reason="native macOS adapter")
def test_swift_helper(tmp_path):
    exe = tmp_path / "check"
    subprocess.run(
        ["swiftc", ROOT / "src/voice_order_mcp/Paste.swift", "-o", exe], check=True
    )
    for file in (ROOT / "examples").glob("*.json"):
        text = Ticket.model_validate_json(file.read_text()).tos()
        for suffix, status in [("", "valid_text"), ("\nSEND", "invalid_ticket")]:
            assert (
                json.loads(
                    subprocess.check_output(
                        [exe, "--check"], input=(text + suffix).encode()
                    )
                )["status"]
                == status
            )
