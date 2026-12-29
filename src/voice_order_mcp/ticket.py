"""Shared, typed order intent. The model never supplies executable text."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, model_validator

MONTHS = [
    "JAN",
    "FEB",
    "MAR",
    "APR",
    "MAY",
    "JUN",
    "JUL",
    "AUG",
    "SEP",
    "OCT",
    "NOV",
    "DEC",
]


class Ticket(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)
    symbol: str = Field(
        pattern=r"^[A-Z]{1,6}$", description="Underlying US ticker, uppercase, e.g. SPY"
    )
    quantity: int = Field(
        gt=0,
        strict=True,
        description="Shares for stocks/ETFs, contracts or whole spreads otherwise",
    )
    limit: Decimal = Field(
        gt=0,
        decimal_places=2,
        description="USD per share or net debit per underlying unit, not total cost",
    )
    strategy: Literal["stock", "call", "put", "bull_call", "bear_put"]
    expiry: date | None = Field(
        None, description="Explicit YYYY-MM-DD, US exchange date"
    )
    long_strike: Decimal | None = Field(None, gt=0, decimal_places=3)
    short_strike: Decimal | None = Field(None, gt=0, decimal_places=3)
    series: Literal["standard", "weekly"] = "standard"

    @model_validator(mode="after")
    def check(self):
        if self.strategy == "stock":
            if (
                any(
                    x is not None
                    for x in (self.expiry, self.long_strike, self.short_strike)
                )
                or self.series != "standard"
            ):
                raise ValueError("Do not include option fields for stocks or ETFs")
            if self.symbol in ("SPX", "XSP", "NDX", "RUT", "VIX"):
                raise ValueError("An index cannot be bought as a stock")
            return self
        if not self.expiry or not self.long_strike:
            raise ValueError("Options require expiry and long_strike")
        if self.strategy in ("call", "put"):
            if self.short_strike is not None:
                raise ValueError("Single options have no short_strike")
        else:
            if self.short_strike is None:
                raise ValueError("Specify both strikes for a vertical")
            width = (self.short_strike - self.long_strike) * (
                1 if self.right == "C" else -1
            )
            if width <= 0:
                raise ValueError("Bull call buys lower, bear put buys higher")
            if self.limit >= width:
                raise ValueError("Debit must be below spread width")
        return self

    @property
    def right(self):
        return "C" if "call" in self.strategy else "P"

    def legs(self):
        if self.strategy == "stock":
            return []
        return [
            {"action": side, "right": self.right, "strike": float(k), "ratio": 1}
            for side, k in [("BUY", self.long_strike), ("SELL", self.short_strike)]
            if k
        ]

    def check_date(self):
        if (
            self.expiry
            and self.expiry < datetime.now(ZoneInfo("America/New_York")).date()
        ):
            raise ValueError("Expired contract. Check the US trading date.")

    def tos(self):
        instrument = self.symbol
        if self.expiry:
            d = self.expiry
            due = f"{d.day} {MONTHS[d.month - 1]} {d.year % 100:02}"
            week = "(Weeklys) " if self.series == "weekly" else ""
            kind = "CALL" if self.right == "C" else "PUT"
            prefix = "VERTICAL " if self.short_strike else ""
            strikes = "/".join(
                format(x, "f").rstrip("0").rstrip(".") if x % 1 else str(int(x))
                for x in (self.long_strike, self.short_strike)
                if x
            )
            instrument = f"{prefix}{self.symbol} 100 {week}{due} {strikes} {kind}"
        return f"BUY +{self.quantity} {instrument} @{self.limit:.2f} LMT"

    def summary(self):
        return {
            "symbol": self.symbol,
            "action": "BUY",
            "quantity": self.quantity,
            "limit": f"{self.limit:.2f}",
            "orderType": "LMT",
            "tif": "DAY",
            "strategy": self.strategy,
            "expiry": str(self.expiry) if self.expiry else None,
            "series": self.series,
            "legs": self.legs(),
        }
