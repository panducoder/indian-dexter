# Zerodha Kite MCP Server — Complete Assessment

> **Repository:** https://github.com/zerodha/kite-mcp-server
> **Official Zerodha project** (under the `zerodha` GitHub org)
> **Language:** Go | **License:** MIT | **Stars:** 219 | **Forks:** 80

---

## Project Health

| Metric | Value |
|---|---|
| Created | February 24, 2025 |
| Last Push | December 18, 2025 |
| Total Commits | ~42 |
| Contributors | 2 (rhnvrm: 41 commits, satyarohith: 1 commit) |
| Open Issues | 39 |
| Go Version | 1.21+ |

Essentially a single-developer project by Rohan Verma (Zerodha engineer). Functional and in active use, but 39 open issues suggest some rough edges.

---

## Complete Tool Inventory (22 Tools)

### Authentication (1 tool)

| Tool | Description | Parameters |
|---|---|---|
| `login` | Generates Kite authorization URL. Start here. | None |

### Portfolio & Account (7 tools)

| Tool | Description | Parameters |
|---|---|---|
| `get_profile` | User profile: name, email, products, exchanges | None |
| `get_margins` | Account funds: available, used margins | None |
| `get_holdings` | Equity holdings | `from`, `limit` (pagination) |
| `get_positions` | Day and net positions | `from`, `limit` |
| `get_orders` | All orders | `from`, `limit` |
| `get_trades` | Trade history | `from`, `limit` |
| `get_mf_holdings` | Mutual fund holdings | `from`, `limit` |

### Market Data (6 tools)

| Tool | Description | Parameters |
|---|---|---|
| `get_quotes` | Full snapshot: OHLC, volume, OI, bid/ask depth. Up to 500 instruments. | `instruments` (e.g., `["NSE:INFY"]`) |
| `get_ltp` | Latest trading price only | `instruments` |
| `get_ohlc` | Open, High, Low, Close | `instruments` |
| `get_historical_data` | Historical candles (minute to daily) | `instrument_token`, `from_date`, `to_date`, `interval`, `continuous`, `oi` |
| `search_instruments` | Search full instruments master list | `query`, `filter_on` (id/name/tradingsymbol/isin/underlying), `from`, `limit` |
| `get_gtts` | Active GTT orders | `from`, `limit` |

### Order-Specific (2 tools)

| Tool | Description | Parameters |
|---|---|---|
| `get_order_history` | State transitions for a specific order | `order_id` |
| `get_order_trades` | Trades against a specific order | `order_id` |

### Trading Actions (6 tools — excluded in hosted version)

| Tool | Description |
|---|---|
| `place_order` | Place regular/CO/AMO/iceberg/auction orders |
| `modify_order` | Modify existing order |
| `cancel_order` | Cancel existing order |
| `place_gtt_order` | Place GTT (single or two-leg) |
| `modify_gtt_order` | Modify GTT |
| `delete_gtt_order` | Delete GTT |

---

## Historical Data Details

Available intervals: `minute`, `3minute`, `5minute`, `10minute`, `15minute`, `30minute`, `60minute`, `day`

| Interval | Historical Depth |
|---|---|
| Minute candles | Up to 60 days |
| Day candles | Up to ~20 years |

Supports continuous futures (`continuous: true`) and open interest (`oi: true`).

**Requires `instrument_token`** — get it from `search_instruments` first.

---

## Instruments Master — The Hidden Gem

The MCP server downloads the complete instruments list daily from `api.kite.trade/instruments.json` at 8:00 AM IST. This list covers **every tradable instrument** across NSE, BSE, MCX, NFO, BFO.

**Fields available per instrument:**
- Identifiers: instrument_token, exchange_token, tradingsymbol, ISIN, exchange
- Pricing: last_price, strike_price, tick_size, upper/lower circuit limits
- Trading: lot_size, multiplier, max_order_quantity, freeze_quantity
- Classification: instrument_type, segment, series
- Temporal: expiry, exercise_date, issue_date, listing_date, maturity_date

**Why this matters for Indian Dexter:** This instruments list is the **best available mapping resource** for Indian tickers. You can:
- Search by ISIN to find the trading symbol across exchanges
- Map NSE symbols to BSE symbols via shared ISIN
- Find all F&O instruments for a given underlying
- Get instrument tokens needed for historical data calls

---

## What It CAN Do (Relevant to Indian Dexter)

1. **Real-time market quotes** — LTP, OHLC, full depth for any listed instrument (up to 500 per call)
2. **Historical price candles** — minute to daily, with OI for derivatives
3. **Ticker resolution** — search instruments by ISIN, symbol, name, or underlying
4. **Portfolio awareness** — see what the user actually holds (enables "scan my portfolio" queries)
5. **Trade execution** — place/modify/cancel orders (self-hosted only)

## What It CANNOT Do (Gaps for Indian Dexter)

1. **No fundamental data** — zero financial statements, earnings, balance sheets, P&L, ratios
2. **No corporate actions** — no dividends, splits, bonus, rights
3. **No news/announcements** — nothing from corporate filings
4. **No analyst estimates**
5. **No insider trading data**
6. **No promoter holding data**
7. **No earnings call transcripts**
8. **No mutual fund scheme search or NAV history** (only your MF holdings)
9. **No option greeks**
10. **No real-time WebSocket streaming** (only request-response)

---

## Deployment Options

| Mode | How | Notes |
|---|---|---|
| **Hosted** | `mcp.kite.trade/mcp` | Zero setup. **Trading tools excluded for safety.** |
| **Self-hosted (HTTP)** | `APP_MODE=http` | REST on localhost:8080. Full tool access including trading. |
| **Self-hosted (SSE)** | `APP_MODE=sse` | Server-Sent Events endpoint |
| **Self-hosted (stdio)** | `APP_MODE=stdio` | Direct Claude Desktop integration |
| **Hybrid** | `APP_MODE=hybrid` | Both `/mcp` and `/sse` |

**Authentication for self-hosted:** Requires Kite Connect developer account (Rs 2,000/month), env vars `KITE_API_KEY` and `KITE_API_SECRET`.

**Authentication for hosted:** No API keys needed. User clicks a Kite login link and grants access.

---

## Rate Limits (Inherited from Kite Connect API)

| Endpoint Type | Limit |
|---|---|
| Quotes | 1 request/second (up to 500 instruments per request) |
| Historical data | 3 requests/second |
| Orders | 10 requests/second |
| Other endpoints | 10 requests/second |

The MCP server does not add additional throttling.

---

## Role in Indian Dexter Architecture

The Kite MCP server fits cleanly as the **Market Data Subagent's backend**. It provides:

```
✅ Price data (real-time + historical)     → Market reaction analysis
✅ Instruments master (with ISIN)          → Ticker resolution for all other subagents
✅ Portfolio holdings                       → "Scan my portfolio" queries
✅ Trade execution                          → Act on insights (self-hosted only)

❌ Fundamentals                             → Need yfinance / nselib / BSE XBRL
❌ Insider trades                           → Need BSE scraper
❌ Analyst estimates                        → Need Wisesheets / Trendlyne scraping
❌ Filings / Annual reports                 → Need BSE/MCA + PDF parsing
❌ Earnings call transcripts               → Need Screener.in scraping
❌ Macro data                              → Need MoSPI API
```

**The biggest win from the Kite MCP server is the instruments master.** It solves the ticker mapping problem that every other data source needs. Search by ISIN → get NSE symbol, BSE code, instrument tokens, lot sizes, and circuit limits — all from one call.

**Secondary win: portfolio integration.** Being able to say "scan my holdings" and cross-reference with fundamental data from other sources creates the most compelling user experience for a personal financial agent.
