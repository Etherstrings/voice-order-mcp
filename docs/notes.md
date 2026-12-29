# 我为什么做了这两个工具

我平时就在桌面上开着 thinkorswim 和 TWS。最想省的那一步，是把聊天里说过的合约、股数和限价再手填一遍。所以我让模型负责整理，打开客户端以后，决定权还在自己手里。

## 嘉信这边，我用的是订单粘贴

[Schwab Trader API](https://developer.schwab.com/products/trader-api--individual) 有个人开发者入口。能申请到的话，可以单独研究 OAuth 授权和官方接口。

我当时卡在手机号这一步，没拿到 API 权限。这是我的申请经历，具体资格和验证方式以嘉信当时给你显示的页面为准。

既然只需要把单子填好，我就用上了 thinkorswim 本身的订单粘贴功能。比如下面两行，第一行是期权，第二行是杠杆 ETF。

```text
BUY +1 SPY 100 (Weeklys) 30 DEC 26 600 CALL @2.10 LMT
BUY +2 TQQQ @40.00 LMT
```

这两行分别来自 [call.json](../examples/call.json) 和 [etf.json](../examples/etf.json)。价格是为了演示随手写的。哪个账户、什么合约、多少股、多少钱，都得在订单输入区再看一眼。

## 盈透有几条路

### 1. 拿报表做复盘

[Flex Web Service](https://www.interactivebrokers.com/docs/web-api/flex-web-service/introduction) 可以用 Token 和查询编号取回预先配好的报表。例如按时间回看成交记录。这条路跟往客户端填单是两件事。

### 2. 把 AI 平台连到盈透

[官方 AI 连接](https://www.interactivebrokers.com/support/faq/content/connecting-ibkr-account-ai-platform-1437187133) 支持在授权后使用相应功能。一个账户同一时间只能连接一个 AI 平台，改授权到另一个平台会断开旧连接。

这里讨论的是由用户审核的 Review & Approve 模式。模型准备指令，人在盈透里检查，决定是否发送。这和下面的本机工具各自独立。

### 3. 我用的本机 TWS 接口

模型把结构化字段交给 [ibkr_draft](../src/voice_order_mcp/tws.py)，脚本连接本机 TWS 的 Socket 端口。这条路径不需要向模型提供 API Key。API 设置里的只读开关和端口要与实际客户端对应。

```python
order = LimitOrder("BUY", quantity, price, tif="DAY", transmit=False)
```

[transmit=False](https://www.interactivebrokers.com/docs/tws-api/doc/orders/place-order) 表示先把单子留在当前 TWS 会话里。重启客户端会清除未传送订单。

## 比如，我说要开一组今天到期的看涨价差

只有这一句话，还缺标的、两个行权价和净限价。把这些信息补齐后，才有下面这张示例草稿。

| 合约 | 动作 | 数量 |
| --- | --- | --- |
| SPY 600 Call | 买入 | 1 |
| SPY 605 Call | 卖出 | 1 |

同一天到期，净支出限价 1.20 美元，两腿放在同一个组合里。这里的速度只指从发起请求到草稿准备好，和成交速度无关。网络、模型、合约匹配和客户端状态都会影响耗时。

[回到安装说明](../README.md) · [直接看示例参数](../examples/spread.json)
