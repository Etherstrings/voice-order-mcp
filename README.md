# voice-order-mcp

> **[中文说明 (Chinese README)](README.zh-CN.md)**

Local MCP tools that validate multi-leg stock and options orders with strict schema guardrails and stage **review-before-send drafts** directly into **thinkorswim (Schwab)** and **Interactive Brokers TWS** (`transmit=False`).

You speak or paste an order into your AI client; the model passes structured parameters; this server validates legs, strikes, expiry, and limits locally—and **stops right before send** so a human always reviews and clicks transmit.

- **Pure local software utility (MIT License)** — no signals, no trading advice, no account custody, no password sharing, and **zero auto-execution endpoints**.

```text
Natural Language / Alert Text
        │
        ▼
  AI Client (Claude / Cursor / Codex)
        │  structured JSON only (Pydantic extra="forbid")
        ▼
  voice-order-mcp (local stdio MCP server)
        ├── schwab_draft ──► thinkorswim Order Entry paste (stops before Confirm & Send)
        └── ibkr_draft   ──► IBKR TWS Socket API (transmit=False, unsubmitted draft in TWS)
```

| Tool | What it does locally | Where it stops |
| --- | --- | --- |
| `schwab_draft` | Formats standard thinkorswim order strings and optionally pastes into thinkorswim on macOS (no Schwab Trader API key required) | Order Entry ticket, before **Confirm & Send** |
| `ibkr_draft` | Connects to local TWS Socket API, qualifies every contract leg, and creates a combo/single limit order with `transmit=False` | Unsubmitted working draft inside TWS for manual review & transmit |

---

## Custom Tooling for Options Rooms & Active Traders

Running a fast options Discord room or trading multi-leg SPX/SPY spreads manually? Common headaches are mistyped vertical/butterfly leg ratios, copy-paste lag during 0DTE moves, and losing exact alert timestamps during post-session recaps.

- **Free 2-Hour Alert Parser Demo**: Email 5–10 anonymized past alerts to [wetherstrings@gmail.com](mailto:wetherstrings@gmail.com?subject=Custom%20Alert%20Parser%20Demo%20-%20voice-order-mcp) and I will build a working local demo parsing your exact room format into thinkorswim/IBKR review-before-send drafts + a timestamped K-line recap view.
- **Full Custom Build ($600–$1,200 flat)**: Tailored parser, leg/ratio/price validation guardrails, local desktop staging (`transmit=False`), and K-line recap viewer delivered with source code and tests.
- **Video Walkthrough**: [Free Mandarin walkthrough on Bilibili](https://www.bilibili.com/video/BV1Lt26zuEWj/) · or run [examples/demo.py](examples/demo.py) locally with no brokerage login.
- **Ready-to-Use Pack**: [**Pro Multi-Leg Checker Pack ($49)**](https://www.patreon.com/Etherstrings/posts/mei-gu-tian-dan-179832288) · [**1-on-1 Guided Setup incl. Pro ($149)**](mailto:wetherstrings@gmail.com?subject=Voice%20Order%20Pro%20-%20guided%20setup).

*Compliance note: All tools and custom builds are independent, non-advisory local software utilities. They do not generate signals, provide investment advice, custody credentials, or automatically transmit live orders.*

---

## Quickstart (No Broker Login Needed)

Requires [uv](https://docs.astral.sh/uv/) and Python 3.12+:

```bash
git clone https://github.com/Etherstrings/voice-order-mcp.git
cd voice-order-mcp
uv sync --locked --python 3.12
uv run python examples/demo.py
```

This spins up a real local MCP client & server and runs two thinkorswim previews plus one IBKR preview with synthetic sample data. To compare how a single spread formats across both brokers:

```bash
uv run voice-order-mcp preview examples/spread.json
```

---

## Example Multi-Leg Spread Payload

```json
{
  "mode": "preview",
  "ticket": {
    "symbol": "SPY",
    "strategy": "bull_call",
    "expiry": "2026-12-30",
    "series": "weekly",
    "long_strike": 600,
    "short_strike": 605,
    "quantity": 1,
    "limit": "1.20"
  }
}
```

| Order Type | `strategy` | Sample |
| --- | --- | --- |
| Stock / ETF / Leveraged ETF | `stock` | [examples/etf.json](examples/etf.json) |
| Long Call / Put | `call` / `put` | [examples/call.json](examples/call.json) |
| Bull Call Debit Spread | `bull_call` | [examples/spread.json](examples/spread.json) |
| Bear Put Debit Spread | `bear_put` | Buy higher strike, sell lower strike |

All limit orders enforce explicit US-Eastern expiry dates, valid strike ordering, and USD debit limits. Ambiguous requests are rejected instead of guessed.

---

## Connect to Your MCP Client

```json
{
  "mcpServers": {
    "voice-order": {
      "command": "uv",
      "args": ["--directory", "/path/to/voice-order-mcp", "run", "--locked", "voice-order-mcp"]
    }
  }
}
```

By default, `mode="preview"` is strictly read-only and returns formatted strings and structured fields. To allow staging unsubmitted drafts locally, add `"env": {"VOICE_ORDER_STAGE": "1"}` and pass `mode="stage"`. **Neither tool contains a live order transmit call.**

---

## Broker Paths

### Schwab / thinkorswim (`schwab_draft`)
Uses thinkorswim's native **"Paste order from clipboard"** entry button—no Schwab Trader API approval or broker credentials needed:

```text
BUY +1 SPY 100 (Weeklys) 30 DEC 26 600 CALL @2.10 LMT
BUY +2 TQQQ @40.00 LMT
```

On macOS, grant Accessibility permission to your terminal/client, detach **All Products** under **Trade** with the Order Entry bar expanded, and run `schwab_draft`. On Windows or custom layouts, copy the preview text directly into thinkorswim's paste button.

### Interactive Brokers TWS (`ibkr_draft`)
Uses local TWS Socket API (`127.0.0.1`, default paper port `7497`, configurable via `IBKR_PORT`, `IBKR_CLIENT_ID`, `IBKR_ACCOUNT`). Qualifies each option leg via `qualifyContractsAsync` and writes a single combo order with `transmit=False` (never auto-retried on ambiguous timeouts to prevent duplicate drafts).

---

## Tests & Verification

```bash
uv run pytest -q
```

Verifies live MCP stdio tool calls, order string formatting, mocked TWS combo staging (`transmit=False`), Pydantic strict validation, and macOS native helper checks offline without opening live trading windows.

[MIT License](LICENSE) · [中文详细说明](README.zh-CN.md) · [Technical Notes (CN)](docs/notes.md)
