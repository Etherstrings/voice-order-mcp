# voice-order-mcp

我说一句想买什么，让大模型把单子填好。最后点不点发送，我自己来。

给嘉信 thinkorswim 和盈透 TWS 写的两个本地 MCP 工具。免费，MIT 协议。语音转文字用你平时聊天的客户端，模型把你说的内容整理成参数，工具只接收结构化订单。这里没有录音上传、选股或自动发送功能。

[看免费版原声演示 · B 站](https://www.bilibili.com/video/BV1Lt26zuEWj/) · [直接试跑本地示例](#先跑一遍不用登录券商)

视频演示免费版如何生成券商草稿。只想复现视频，按下面的示例试跑即可，不用购买。若要对照两份草稿查漏腿或张数差异，见[配置和逐腿核对](#配置和逐腿核对)。

| 工具 | 在电脑上做什么 | 停在哪里 |
| --- | --- | --- |
| `schwab_draft` | 生成订单文本，macOS 可粘进 thinkorswim | 订单输入，点「确认并发送」之前 |
| `ibkr_draft` | 通过本机 TWS API 创建限价单，固定 `transmit=False` | 等你在 TWS 里检查和传送 |

[我为什么这么做，盈透的三条接入路径有什么区别？](docs/notes.md)

## 配置和逐腿核对

假设一笔蝶式有三组，每组的比例是 1∶2∶1。预览里三条腿写成了 3、3、3 张，第二腿就少了 3 张。付费工具可以把「每组数量 2 → 1」和「总张数 6 → 3」一起标出来。下面两种服务可选，原仓库继续免费使用。

- **[美股填单助手 Pro · 网页版 US$49 买断](https://www.patreon.com/Etherstrings/posts/mei-gu-tian-dan-179832288)**　下载后解压，双击 `START.html`。含中英文配置向导、安装自检、五个示例、离线核对页和两个可选的本地 MCP 核对工具。可检查你提供的两份草稿，支持嘉信与盈透预览格式。独立核对页只需浏览器，核对 MCP 需 Node.js 18+。安装自检首次需联网另取免费项目及 uv。Mac 已实测，Windows 已测配置生成，未实机验证启动脚本。
- **[预约一对一安装验收 · US$149 含 Pro](mailto:wetherstrings@gmail.com?subject=Voice%20Order%20Pro%20%7C%20US%24149%20setup%20inquiry&body=OS%3A%20%0AMCP%20client%3A%20%0APreview%20format%3A%20%0ATime%20zone%3A%20)**　先发操作系统、AI 客户端、要试的预览格式和方便的时区，确认兼容性和时间后再约。无需先买 $49 版。一起在你的电脑上验证工具能被发现、演示预览能生成、故意填错的一条腿能被找出。邮箱为 wetherstrings@gmail.com，请勿发送账户信息、截图或密码。

The [free walkthrough](https://www.bilibili.com/video/BV1Lt26zuEWj/) is in Mandarin. Run [the local demo](examples/demo.py) to preview sample drafts without a brokerage login. The optional Pro checker compares two drafts you supply.

[**English · $49 download**](https://www.patreon.com/Etherstrings/posts/mei-gu-tian-dan-179832288) · [**$149 guided setup, software included**](mailto:wetherstrings@gmail.com?subject=Voice%20Order%20Pro%20-%20guided%20setup). We’ll verify local tool discovery, a sample preview and a deliberately mismatched leg together. Send only your OS, MCP client, desired preview format and time zone. No separate download purchase is needed for guided setup.

两项均为独立技术工具或服务。示例使用虚构数据，核对结果只说明输入之间的差异。无需交出账户或密码，不提供投资建议、代客操作或交易执行。第三方 AI 客户端可能把输入和结果传给模型服务商。仅需本地处理时，使用独立核对页。

## 先跑一遍，不用登录券商

装好 [uv](https://docs.astral.sh/uv/) 后打开终端。示例用固定日期和虚构价格，仅演示格式，不代表行情或持仓。

```bash
git clone https://github.com/Etherstrings/voice-order-mcp.git
cd voice-order-mcp
uv sync --locked --python 3.12
uv run python examples/demo.py
```

这会启动一个真正的 MCP 客户端和本地服务，跑两次嘉信预览和一次盈透预览。只想看同一笔单在两个客户端里长什么样，可以跑 `uv run voice-order-mcp preview examples/spread.json`。

## 跟模型怎么说

> 帮我在盈透预览一组 SPY 看涨价差。12 月 30 日到期，2026 年的周合约，买 600 的 Call，卖 605 的 Call，净支出限价 1.20 美元。只看草稿。

模型调用 `ibkr_draft` 时传入的参数如下。短腿和长腿放在一张组合单里，不会拆成两笔分别发送。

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

| 你要填的单 | strategy | 例子 |
| --- | --- | --- |
| 正股、ETF、杠杆 ETF | `stock` | [两股 ETF](examples/etf.json) |
| 买入看涨或看跌期权 | `call` / `put` | [一张 Call](examples/call.json) |
| 看涨借记价差 | `bull_call` | [买低行权价，卖高行权价](examples/spread.json) |
| 看跌借记价差 | `bear_put` | 买高行权价，卖低行权价 |

仅支持美元买入限价单。股票数量按股，期权按标准合约张数，垂直价差按 1∶1 组合的组数。限价按每股或每份标的单位填写，合约乘数按 100。到期日用美东交易日期，“今天到期”也要落实成明确日期。有歧义就让模型追问，别猜数量和价格。

## 接到自己的大模型

用支持 stdio 的 MCP 客户端加载下面的配置。把路径换成克隆仓库的绝对路径。桌面程序找不到 uv 时，把 command 换成 uv 的完整路径。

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

默认 `mode="preview"`，只返回文本和字段。要在客户端里填草稿，把 `"env": {"VOICE_ORDER_STAGE": "1"}` 加到上面的 voice-order 对象里，重启 MCP 服务，再明确让模型调用 `mode="stage"`。这项设置给模型写入草稿的能力。两个工具都没有发送接口。

## 嘉信 · thinkorswim

我用的是客户端订单输入区自带的「从剪贴板粘贴订单」。这条路径不用申请 Schwab Trader API，也不需要把券商密码交给模型。

```text
BUY +1 SPY 100 (Weeklys) 30 DEC 26 600 CALL @2.10 LMT
BUY +2 TQQQ @40.00 LMT
```

1. 在 macOS 装好 Xcode Command Line Tools。给启动工具的程序授予辅助功能权限。
2. 登录 thinkorswim，在「交易」里把「所有金融产品」脱离成独立窗口。展开订单输入区，确保窗口可见、草稿栏为空，先选对账户。
3. 调用 `schwab_draft`。原生助手仅查找粘贴按钮，临时使用系统剪贴板，尝试恢复原内容。粘贴后检查买卖方向、代码、每腿、数量、限价、有效期和账户。确认与发送由你操作。

不同版本、语言和布局的控件名称可能不同。找不到控件时，复制预览里的 text，用客户端的粘贴订单按钮即可。Windows 也能这样用。看到 `rows_visible_verify_manually` 只说明出现了订单行。出现 `inspect_before_retry` 时先看客户端，避免重复填单。

## 盈透 · Trader Workstation

这一条走本机 Socket API，与盈透官方 AI 连接器独立。无需把 API 密钥贴进聊天。

1. 打开 TWS 的 Global Configuration → API → Settings，核实 Enable ActiveX and Socket Clients、Socket Port 和本机访问设置。写入草稿要求关闭 Read-Only API。这个权限也会影响其他获准连接的程序，建议先用模拟账户验证。
2. 工具连接 `127.0.0.1`。端口默认 7497，按自己的 TWS 设置填写 `IBKR_PORT`。默认 `IBKR_CLIENT_ID=87`，与其他程序冲突时换一个正整数。多账户时在本机环境变量中指定 `IBKR_ACCOUNT`，不要提交凭据或账户信息。
3. `ibkr_draft` 查询合约并核对各腿，用 `transmit=False` 写入整张订单。状态 `check_tws` 表示需要在 TWS 里查看。未传送的订单只在当前会话中保留，重启会清除。连接超时或出现提示，先去订单栏确认，再决定是否重试。

[盈透官方连接设置](https://www.interactivebrokers.com/support/faq/content/configure-tws-ib-gateway-api-28236629) · [未传送订单说明](https://www.interactivebrokers.com/docs/tws-api/doc/orders/place-order) · [官方 AI 连接说明](https://www.interactivebrokers.com/support/faq/content/connecting-ibkr-account-ai-platform-1437187133)

## 测试范围

`uv run pytest -q` 验证真实 MCP stdio 调用、订单格式、模拟 TWS 写入及 macOS 原生助手的离线参数检查。测试不会打开券商下单界面。公开版本未在真实账户发送订单，客户端兼容性需要按版本核实。示例不承诺延迟或成交结果。

[MIT License](LICENSE)
