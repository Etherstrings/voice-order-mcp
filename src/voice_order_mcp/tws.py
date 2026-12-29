"""Local socket adapter. No server-supplied host, order ID or transmit argument."""

import asyncio
import os
from decimal import Decimal

from .ticket import Ticket


def instruments(t: Ticket, lib):
    if not t.expiry:
        return [lib.Stock(t.symbol, "SMART", "USD")]
    cls = "SPXW" if t.symbol == "SPX" and t.series == "weekly" else t.symbol
    return [
        lib.Option(
            t.symbol,
            t.expiry.strftime("%Y%m%d"),
            leg["strike"],
            t.right,
            "SMART",
            multiplier="100",
            currency="USD",
            tradingClass=cls,
        )
        for leg in t.legs()
    ]


def make_order(t, lib):
    price = float(t.limit)
    if Decimal(str(price)) != t.limit:
        raise ValueError("Price cannot be represented exactly")
    return lib.LimitOrder(
        "BUY", t.quantity, price, tif="DAY", transmit=False, orderRef="VoiceOrderDraft"
    )


async def stage(t: Ticket, ib, lib, account=""):
    t.check_date()
    accounts = ib.managedAccounts()
    if not account and len(accounts) == 1:
        account = accounts[0]
    if not account or account not in accounts:
        raise ValueError("Configure IBKR_ACCOUNT locally for the intended TWS account")
    legs = instruments(t, lib)
    resolved = await asyncio.wait_for(ib.qualifyContractsAsync(*legs), 12)
    if len(resolved) != len(legs) or any(not getattr(x, "conId", 0) for x in resolved):
        raise ValueError(
            "Contract missing or ambiguous. Check symbol, expiry, series and strikes."
        )
    for item, leg in zip(resolved, t.legs()):
        if (
            item.symbol != t.symbol
            or item.right != t.right
            or item.strike != leg["strike"]
            or item.lastTradeDateOrContractMonth[:8] != t.expiry.strftime("%Y%m%d")
            or str(item.multiplier) != "100"
        ):
            raise ValueError("Qualified contract differs from requested leg")
    if len(legs) == 1:
        contract = resolved[0]
    else:
        if resolved[0].conId == resolved[1].conId:
            raise ValueError("Identical leg IDs")
        contract = lib.Contract(
            secType="BAG",
            symbol=t.symbol,
            currency="USD",
            exchange="SMART",
            comboLegs=[
                lib.ComboLeg(
                    conId=x.conId, ratio=1, action=leg["action"], exchange="SMART"
                )
                for x, leg in zip(resolved, t.legs())
            ],
        )
    order = make_order(t, lib)
    order.account = account
    if order.transmit is not False or order.orderId or order.parentId or order.whatIf:
        raise RuntimeError("Unexpected order flags")
    events = []

    def handle(req, code, *_):
        if req == order.orderId:
            events.append(int(code))

    ib.errorEvent += handle
    try:
        ib.placeOrder(contract, order)
        await asyncio.sleep(1.0)
    finally:
        ib.errorEvent -= handle
    # TWS can withhold callbacks for untransmitted orders. Never report acceptance
    # based on the local Trade object and never replay automatically.
    return {
        "status": "check_tws",
        "transmit": False,
        "messages": events,
        "note": "Inspect Orders in this TWS session before doing anything else. No automatic retry.",
    }


async def connect_and_stage(t):
    import ib_async as lib

    ib = lib.IB()
    port = int(os.environ.get("IBKR_PORT", "7497"))
    client = int(os.environ.get("IBKR_CLIENT_ID", "87"))
    if client <= 0:
        raise ValueError("Use a unique positive IBKR_CLIENT_ID")
    try:
        await ib.connectAsync(
            "127.0.0.1",
            port,
            clientId=client,
            timeout=6,
            fetchFields=lib.StartupFetch(0),
        )
        return await stage(t, ib, lib, os.getenv("IBKR_ACCOUNT", ""))
    finally:
        if ib.isConnected():
            ib.disconnect()
