# Indian Financial Data API Landscape — Comprehensive Research

> **Research Date:** February 21, 2026
> **Context:** Adapting [Dexter](https://github.com/virattt/dexter) (a US financial analysis agent) for Indian markets. This document maps every data source — APIs, Python libraries, scrapers, XBRL feeds, and commercial providers — needed to replicate Dexter's capabilities for BSE/NSE-listed companies.

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Financial Statements](#1-financial-statements)
3. [Analyst Consensus Estimates](#2-analyst-consensus-estimates)
4. [Insider Trading & Promoter Holdings](#3-insider-trading--promoter-holdings)
5. [Regulatory Filings & Annual Reports](#4-regulatory-filings--annual-reports)
6. [Earnings Call Transcripts](#5-earnings-call-transcripts)
7. [Market Price Data](#6-market-price-data)
8. [Financial News & Market Reaction](#7-financial-news--market-reaction)
9. [Macro-Economic Data](#8-macro-economic-data)
10. [Indian Fintech Platforms (No API)](#9-indian-fintech-platforms-no-api)
11. [Ticker Mapping Challenge](#10-ticker-mapping-challenge)
12. [XBRL in India](#11-xbrl-in-india)
13. [Open Source Ecosystem](#12-open-source-ecosystem)
14. [Assembled Stack for Indian Dexter](#13-assembled-stack-for-indian-dexter)
15. [India vs. US Comparison](#14-india-vs-us-comparison)
16. [The Startup Opportunity](#15-the-startup-opportunity)

---

## Executive Summary

**There is no single Indian API equivalent to the US Financial Datasets API.** The Indian financial data ecosystem is fragmented across multiple regulators (BSE, NSE, MCA, SEBI), none of whom offer public developer APIs. Rich data exists on platforms like Tijori Finance, Trendlyne, Screener.in, and MoneyControl — but none expose it programmatically.

However, the situation is better than expected:
- **Financial statements** are solvable via `yfinance`, `nselib`, and BSE XBRL filings
- **Market price data** is well-solved via broker APIs (Kite Connect, Dhan, ICICI Breeze)
- **Macro-economic data** is fully solved via MoSPI API and RBI
- **Earnings call transcripts** are available via Screener.in scraping
- **Insider trading** requires BSE scraping but the data exists
- **Analyst estimates** remain the hardest unsolved gap — no free structured API exists

Building an Indian Dexter requires stitching together 5-7 data sources instead of 1, with a mix of APIs, scrapers, XBRL parsers, and PDF extractors.

---

## 1. Financial Statements

### Sources Evaluated

#### yfinance (Yahoo Finance) — Best Free Starting Point
- **Coverage:** NSE (`.NS` suffix) and BSE (`.BO` suffix) tickers
- **Data:** Income statements, balance sheets, cash flow statements (quarterly and annual)
- **Format:** pandas DataFrames via Python library
- **Cost:** Free
- **Reliability:** Unofficial — Yahoo can break it anytime. 12,000+ GitHub stars, actively maintained
- **Limitations:** Data quality for Indian companies is inconsistent. Some fields may be missing for smaller companies
- **Usage:** `import yfinance as yf; stock = yf.Ticker("RELIANCE.NS"); stock.financials`

#### nselib — Best Open Source for NSE Data
- **Coverage:** NSE-listed companies only
- **Data:** Has `financial_results_for_equity()` function — rare for Indian OSS libraries
- **Format:** Python library
- **Cost:** Free (open source)
- **Version:** v2.4.3 (February 2026), actively maintained
- **Reliability:** Scrapes NSE website — subject to rate limiting and breakage when NSE changes their site
- **Also provides:** Bulk deals, block deals, corporate actions, FII/DII stats, derivatives data

#### BSE XBRL — Most Reliable Structured Data
- **Coverage:** All BSE-listed companies
- **Data:** Quarterly financial results in XBRL format — both "Std XBRL" (standalone) and "Con XBRL" (consolidated)
- **Format:** XBRL/XML files conforming to Indian XBRL taxonomy (Ind-AS based)
- **Cost:** Free to download
- **Access method:** Navigate to `bseindia.com/corporates/Comp_Resultsnew.aspx`, search for company, click XBRL download link. Uses ASP.NET postback forms — no clean REST URL. Requires Playwright-based scraping.
- **Historical depth:** Several years (interface shows "Beyond last 1 year" filtering)
- **Why this matters:** This is the closest thing India has to EDGAR's structured data. The XBRL contains actual line-item financial data (revenue, expenses, profit, EPS, etc.) in parseable XML.

#### EODHD — Best Commercial Option
- **Coverage:** Claims 60+ global exchanges including India
- **Data:** Income statements, balance sheets, cash flow, earnings data, financial ratios
- **Format:** REST API returning JSON
- **Cost:** $59.99/month (Fundamentals tier). EOD-only tier at $19.99/month
- **Historical depth:** 20+ years for major companies
- **Rate limits:** 100K+ API calls/day
- **Note:** Indian exchange coverage breadth needs verification before committing

#### Alpha Vantage — Needs Testing
- **Coverage:** BSE tickers confirmed (e.g., `RELIANCE.BSE`)
- **Data:** Daily OHLCV confirmed. Fundamental data endpoints exist (income statement, balance sheet, cash flow, earnings) but **unverified for Indian companies** — may return empty
- **Cost:** Free (25 calls/day), paid from $49.99/month
- **Recommendation:** Get a free API key and test fundamental endpoints with 10 large-cap Indian tickers before relying on this

#### Screener.in — Rich Data, No API
- **Coverage:** 5,000+ Indian companies
- **Data:** 10+ years annual P&L, balance sheets, cash flows, ratios. 3+ years quarterly data. Peer comparisons.
- **Format:** HTML tables on website. "Export to Excel" button available.
- **API:** None. Unofficial scrapers exist:
  - `screener-scraper-pro` (TypeScript/npm) — extracts P&L, balance sheets, cash flows, ratios, shareholding, growth metrics
  - `pulkitv/stock-scraper` (Python with GUI)
- **Data source:** C-MOTS Internet Technologies Pvt Ltd (data aggregator)

#### Financial Modeling Prep (FMP) — Uncertain
- **Indian coverage:** Claims "global exchanges" but NSE/BSE not explicitly named. Only "Ultimate" tier ($149/month) claims global coverage.
- **Recommendation:** Risky investment without testing first

#### CMIE Prowess — Institutional Only
- **Coverage:** The gold standard for Indian corporate financials. Used by academics, RBI, financial institutions.
- **Data:** Comprehensive, going back decades
- **Cost:** Rs 5-10 lakh+/year (~$6,000-12,000)
- **Access:** Desktop application only. No developer API.
- **Verdict:** Irrelevant for individual developers unless you have institutional access

### Recommendation

```
Prototype:  yfinance (free, fast, covers most companies)
Supplement: nselib (NSE-specific financial results)
Validate:   Alpha Vantage free key (cross-check data quality)
Production: BSE XBRL scraper + parser (most reliable structured source)
Fallback:   EODHD at $59.99/month (if you need commercial reliability)
```

---

## 2. Analyst Consensus Estimates

**This is the hardest unsolved gap in Indian markets.** No free structured API exists for consensus estimates on Indian stocks.

### Sources Evaluated

#### Wisesheets — Most Promising Affordable Option
- **Coverage:** Lists NSE (India) as a supported exchange
- **Data:** Analyst estimates (EPS, revenue), financial statements, 30 years historical data
- **Format:** Google Sheets/Excel add-on only — **no REST API**
- **Cost:** $60-120/year
- **Caveat:** Data standardized to "XBRL US GAAP Taxonomy" — may not fit Indian Ind-AS reported financials well
- **Action:** Test with large-cap NSE tickers before relying on it

#### yfinance — Unreliable for India
- **Data attributes:** `analyst_price_targets`, `recommendations`, `earnings_estimate`, `revenue_estimate`
- **Reality:** These fields **frequently return empty for Indian stocks**
- **Action:** Test with Reliance, TCS, Infosys, HDFC Bank — if they work for top-10 by market cap, you have partial coverage

#### Trendlyne Forecaster — Richest Indian Source (No API)
- **Coverage:** India-focused, comprehensive
- **Data:** Target prices, EPS estimates, revenue estimates, buy/sell/hold counts from Indian brokers
- **API:** None whatsoever
- **Access:** Web UI only. Subscription-based for advanced features
- **Scraping potential:** Possible but fragile and against ToS

#### Simply Wall St — Broad Coverage (No API)
- **Coverage:** **5,451 Indian companies** — verified
- **Data sourced from:** S&P Global Market Intelligence
- **Data:** Analyst targets (e.g., 51 analysts covering Reliance), earnings growth forecasts, fair value estimates
- **API:** None
- **Cost:** Freemium

#### LSEG I/B/E/S — Gold Standard (Enterprise Only)
- **Coverage:** 90+ countries, 23,000+ companies, India confirmed
- **Data:** 360+ financial measures, sourced from 950+ contributing firms and 19,000+ analysts
- **Format:** REST API with JSON/CSV delivery
- **Cost:** $10,000-$100,000+/year (enterprise pricing only)

#### FMP & EODHD — Unverified
- Both have analyst estimate endpoints and claim global coverage
- Indian coverage is **not confirmed** — needs testing with free API keys

#### What Definitively Does NOT Work
- All Indian broker APIs (Zerodha, Angel One, Upstox) — trading only, no research data
- NSE/BSE official sources — no analyst estimates
- All Indian Python libraries (nsetools, nselib, jugaad-data) — market data only
- Screener.in — excellent for historicals, no forward estimates

### Recommendation

```
Step 1: Test yfinance with top-20 large caps (free, 5 minutes)
Step 2: Sign up for Wisesheets ($60/year), test NSE estimate functions
Step 3: Get free API keys for FMP and EODHD, test estimate endpoints
Step 4: If all fail → scrape Trendlyne Forecaster (richest Indian source)
Step 5: For enterprise → contact LSEG for I/B/E/S pricing
```

---

## 3. Insider Trading & Promoter Holdings

### Insider Trading (SEBI PIT Disclosures)

#### BSE — Most Accessible Primary Source
- **URL:** `bseindia.com/corporates/Insider_Trading_new.aspx`
- **Data:** PIT disclosures — name, designation, transaction type (buy/sell), shares, price, filing date
- **Access:** Web-based search with Excel download. Queryable in 90-day windows.
- **Technical:** ASP.NET postback forms, not REST API. Old `api.bseindia.com` endpoints now return 301 redirects (deprecated).
- **Scraping approach:** Playwright for ASP.NET postbacks → Excel download → parse

#### NSE — Undocumented API (Fragile)
- **Endpoints:** `/api/corporates-pit` and `/api/corporate-shareholding-quarter` exist as undocumented internal REST APIs
- **Access:** Requires cookie-based session management (hit homepage first, capture cookies, then use them for API calls)
- **Reliability:** NSE aggressively blocks automated access. Multiple timeout failures observed during research.

#### SEBI — No Data API
- SEBI is a regulator, not a data provider. It mandates disclosures but doesn't host a searchable database with API access.

### Promoter Holdings & Pledging

#### NSE XBRL Archives — Best Structured Source
- **Data:** Quarterly shareholding patterns — promoter %, public %, FII %, DII %, pledge percentage
- **Format:** XBRL/XML files
- **GitHub repos:** `nse_shareholding_patterns` and `NSE-Shareholding-Patterns-Scraper` demonstrate this is viable
- **Historical depth:** Goes back several years

#### Screener.in — Aggregate View
- Shows aggregate shareholding data going back to 2017
- No API — scraping required

### Related: Bulk & Block Deals

#### nselib — Direct Access
- Has `bulk_deal_data()` and `block_deals_data()` functions
- Free, open source

### What Does NOT Work
- Every Indian Python library (nsetools, nsepython, NseIndiaApi, jugaad-data, nsepy, bsedata) — none cover insider trading or shareholding
- All broker APIs — trading only, no corporate filings
- Trendlyne, StockEdge, Tijori Finance, MoneyControl — display the data on web but no API

### Recommendation

```
Insider trades:      BSE Playwright scraper (primary) → NSE cookie-based API (fallback)
Shareholding:        NSE XBRL parsing (quarterly promoter/public/FII/DII splits)
Bulk/block deals:    nselib (direct Python access)
Promoter pledging:   NSE XBRL archives or Screener.in scraping
Schedule:            Daily cron for insider trades, quarterly for shareholding
```

---

## 4. Regulatory Filings & Annual Reports

### The Structural Problem

India has **no equivalent of SEC EDGAR**. Corporate filings are split across four regulators:

| Regulator | What They Host | API? |
|---|---|---|
| BSE | Quarterly results (XBRL), annual reports (PDF), corporate announcements | No. Old API deprecated (301 redirects) |
| NSE | Financial results (PDF), annual reports, shareholding patterns | No. Undocumented internal JSON APIs with aggressive blocking |
| MCA (Ministry of Corporate Affairs) | Annual returns (MGT-7), financial statements (AOC-4 in XBRL), charges, director info | No. CAPTCHAs, login required |
| SEBI | Regulatory orders, circulars. Does not host company filings. | No |

### What's Available in Structured Format

- **Quarterly results:** Available as XBRL from BSE (standalone and consolidated). This is the best structured data source.
- **Annual financial statements:** MCA mandates XBRL filing (Form AOC-4 XBRL) for listed companies and companies with paid-up capital > Rs 5 crore or turnover > Rs 100 crore. But MCA21 portal has no bulk download capability.
- **Annual reports:** PDF only. Available through BSE company pages, NSE, and Screener.in.
- **Indian XBRL taxonomy:** Based on Ind-AS (converged with IFRS). Maintained by MCA and ICAI.

### Commercial Data Providers

#### Accord Fintech (ACE Datafeed) — Most Comprehensive
- **Data:** Stock market data, corporate announcements, company info, historical data
- **Delivery:** FTP and API
- **Contact:** +91-22-67834000, info@accordfintech.com
- **Note:** This is likely the most comprehensive structured data provider for Indian corporate data. Commercial pricing — needs inquiry.

#### C-MOTS Internet Technologies
- Backend data provider for Screener.in and other platforms
- Commercial data feed provider. Not publicly documented.

#### Tofler & Zauba Corp
- Built databases from MCA data
- Tofler offers per-report purchases (Rs 249 - Rs 2,999). No bulk API.

### Recommendation

```
Quarterly results:   BSE XBRL scraping + parsing (structured, reliable)
Annual financials:   yfinance (quick) → BSE XBRL (production)
Annual reports:      BSE company pages → PDF download → pdfplumber/PyMuPDF + LLM extraction
MCA filings:         Tofler (per-report) or Accord Fintech (commercial API)
```

---

## 5. Earnings Call Transcripts

### Best Sources

#### Screener.in — Best Free Source
- **Coverage verified:** Reliance (since 2016), TCS (~40+ transcripts since 2016), Infosys (24+ since 2017), HDFC Bank (20+ since 2018), Sun Pharma (28+ since 2020), hundreds more
- **Format:** PDF transcripts, AI summaries, PPT presentations, YouTube recording links
- **Scraping tools:**
  - `pulkitv/stock-scraper` (Python with GUI) — explicitly supports earnings call transcript download
  - `screener-scraper-pro` (TypeScript/npm) — confirmed concall data extraction including transcript, PPT, recording links. No API key needed.

#### BSE/NSE — Primary Source
- SEBI now mandates conference call transcript filings for top listed companies (post-2023 LODR amendments)
- Filed as PDFs in corporate announcements sections
- Free public data

#### AlphaSpread
- Verified Indian coverage: Reliance transcripts from Q3 2021 through Q1 2026
- Full transcripts + AI-generated summaries
- Web platform only, no API

#### Quartr — Potential Enterprise API
- 14,000+ companies across 27 markets
- **Dedicated API product** returning structured JSON with speaker identification, timestamps, audio (MP3)
- India coverage unconfirmed — needs sales verification
- Designed for AI/LLM use cases

#### TIKR
- 100,000+ stocks, 92 countries. India highly likely but unconfirmed.
- Transcripts: 90-day free, 1-year ($25/mo), 10-year with search ($55/mo)
- No API access

#### ResearchBytes
- Indian-focused platform covering small/mid/large-cap companies
- Concall transcripts, management interviews, analyst reports, investor presentations
- No API

### DIY Speech-to-Text Pipeline
Many Indian earnings calls are available on YouTube. Pipeline:
1. `yt-dlp` to download audio
2. OpenAI Whisper (free, open source, handles Indian English accents well) for transcription
3. `pyannote.audio` for speaker diarization
4. Post-processing to structure into Q&A format

Google Cloud Speech-to-Text also has a specific Indian English model.

### Recommendation

```
Primary:    Screener.in scraping (stock-scraper or screener-scraper-pro)
Parse:      pdfplumber for PDF transcript extraction
Fallback:   YouTube → Whisper → pyannote (DIY pipeline)
Enterprise: Contact Quartr to verify India coverage
```

---

## 6. Market Price Data

This category is **well-solved** in India through broker APIs.

### Broker APIs (Require Trading Account)

| Broker | Real-time | Historical | WebSocket | Cost | Standout Feature |
|---|---|---|---|---|---|
| **Zerodha Kite Connect** | 500-1000 instruments/request | 8 intervals (1min to daily) | 3000 instruments, 3 connections | Rs 2,000/month | Industry standard, best ecosystem |
| **Dhan API** | 1000 instruments/request | Daily data back to inception | Yes | Free with account | Best rate limit docs (5/sec, 100K/day) |
| **ICICI Direct Breeze** | Yes | **10 years of 1-second OHLCV candles** | Yes | Free with account | Most granular historical data |
| **Upstox** | Yes | Yes | Yes | Free with account | Solid alternative |
| **Angel One SmartAPI** | Yes | Yes | Yes | Free with account | Documentation sparse |
| **FYERS** | Yes | Yes | 200 symbols | Rs 500/month | Lower WebSocket limit |

### Free/Open Source

| Library | Data | Historical | Maintained? |
|---|---|---|---|
| **jugaad-data** | NSE equities, F&O, indices, bhavcopy, RBI rates | Yes | v0.29 (Nov 2025) ✓ |
| **yfinance** | `.NS`/`.BO` tickers | ~60 days intraday | Yes ✓ |
| **nsetools** | Live NSE quotes | No candle data | v2.0.1 (Mar 2025) ✓ |
| **nsepy** | NSE historical | — | Dead (2020) ✗ |
| **investpy** | — | — | Dead (2022) ✗ |

### Global APIs

| Provider | Indian Coverage | Cost | Notes |
|---|---|---|---|
| **EODHD** | Claims India (60+ exchanges) | $19.99/month EOD | Best value if coverage verified |
| **Alpha Vantage** | `RELIANCE.BSE` confirmed | Free (25/day), $49.99/mo | 20+ years daily data |
| **Twelve Data** | Likely (84 markets) | $229/month Pro | Needs verification |
| **Polygon.io** | **No Indian coverage** | — | US-centric, avoid |

### Recommendation

```
Prototype:  yfinance + jugaad-data (free, fast)
Production: Zerodha Kite Connect (Rs 2,000/month, industry standard)
Historical: ICICI Breeze (10 years 1-second candles, free with account)
Budget:     Dhan API (free, good rate limits)
```

---

## 7. Financial News & Market Reaction

| Source | Type | Indian Coverage | Cost |
|---|---|---|---|
| **GNews** | REST API | 80K+ sources globally, India included, archive from 2020 | EUR 0-250/month |
| **NewsAPI** | REST API | 150K+ sources, `country=in&category=business` filter | $0-1,750/month |
| **Web search** (Exa, Perplexity, Tavily) | Search API | Works for Indian financial news | Various |
| **Moneycontrol** | Scraping | Largest Indian financial portal | No API |
| **Economic Times, LiveMint, NDTV Profit** | Scraping | Major Indian business news | No API |

**Verdict:** News/reaction is solvable with GNews or NewsAPI for structured access, plus general web search for analyst commentary. Same approach as US Dexter.

---

## 8. Macro-Economic Data

**Fully solved.** Two excellent sources:

### MoSPI API (Already Configured as MCP Server)
| Dataset | Coverage |
|---|---|
| PLFS | Employment, unemployment rate, wages (quarterly + annual) |
| CPI | Consumer inflation — 600+ items, state-level breakdowns |
| IIP | Industrial production index |
| ASI | 57 factory-sector indicators (working capital, depreciation, etc.) |
| NAS | GDP, GVA, national accounts |
| WPI | Wholesale inflation — 1,000+ items |
| Energy | Supply and consumption statistics |

### RBI Database on Indian Economy (DBIE)
| Frequency | Data |
|---|---|
| Daily | LAF, money market, reference rates |
| Weekly | Currency, forex, reserve money |
| Monthly | ATM/POS, NEFT/RTGS, sectoral credit |
| Quarterly | Balance of Payments, external debt, industrial surveys |
| Annual | Banking statistics, financial accounts, investment |

### jugaad-data
- Also provides RBI reference rates via Python

---

## 9. Indian Fintech Platforms (No API)

These platforms have excellent data but **none offer developer APIs**:

| Platform | Data Richness | API? | Notes |
|---|---|---|---|
| **Tijori Finance** | 6,000+ companies, 10yr financials, operational metrics, revenue mix, macro data | **No** | Closest to a one-stop-shop for Indian fundamentals |
| **Trendlyne** | Screeners, insider trades, corporate actions, fundamentals, MF data, F&O, DII/FII | **No** | Best for insider trading data |
| **Tickertape** (Smallcase) | Screener, financials, dividends, insider activity, ESG, analyst estimates | **No** | Has analyst estimates in Pro tier |
| **Screener.in** | 10yr financials, quarterly results, ratios, concall transcripts | **No** | Most scraper-friendly |
| **MoneyControl** | Most comprehensive Indian portal — financials, news, insider trades, estimates, MF | **No** | If this had an API, it would solve everything |
| **StockEdge** | Scans, patterns, analytics | **No** | Consumer app |
| **Value Research** | Mutual funds primarily, some stock data | **No** | MF research focused |
| **SimplyWall St** | 5,451 Indian companies, S&P Global sourced data | **No** | Excellent analysis, no programmatic access |

---

## 10. Ticker Mapping Challenge

Indian markets lack a universal ticker system:

| System | Example (Reliance) | Used By |
|---|---|---|
| NSE Symbol | `RELIANCE` | NSE, most screeners |
| BSE Scrip Code | `500325` | BSE |
| ISIN | `INE002A01018` | Cross-exchange, MCA |
| Kite format | `NSE:RELIANCE` | Zerodha |
| yfinance format | `RELIANCE.NS` / `RELIANCE.BO` | Yahoo Finance |
| Alpha Vantage format | `RELIANCE.BSE` | Alpha Vantage |

**Best mapping resource:** Kite Connect instruments CSV — contains both NSE and BSE listings with ISIN cross-references. Updated daily.

**Recommendation:** Build a ticker resolver as the first component. Accept NSE symbol as canonical, map to all other formats via instruments CSV + ISIN lookup.

---

## 11. XBRL in India

### Who Mandates XBRL
1. **MCA:** Financial statements (Form AOC-4 XBRL) for listed + large companies
2. **BSE:** Quarterly financial results (standalone and consolidated)
3. **RBI:** Banking sector filings

### Taxonomy
- Custom Indian XBRL taxonomy based on Ind-AS (converged with IFRS)
- Maintained by MCA and ICAI (Institute of Chartered Accountants of India)

### What's Filed in XBRL
- Quarterly financial results (income statement data) — via BSE
- Annual financial statements (balance sheet, P&L, cash flow, notes) — via MCA
- Banking prudential returns — via RBI

### The Gap
- **No equivalent of EDGAR's bulk XBRL download** exists
- BSE XBRL requires scraping ASP.NET pages to get download links
- MCA XBRL is locked behind CAPTCHAs and login
- No government-provided XBRL-to-JSON conversion service

---

## 12. Open Source Ecosystem

The open-source ecosystem for Indian financial data is thin:

| Project | Stars | Language | What It Does |
|---|---|---|---|
| **stock-market-india** (maanavshah) | 1,000 | JavaScript | NSE/BSE basic API |
| **jugaad-data** | 488 | Python | NSE prices + RBI data |
| **nsepython** | 336 | Python | NSE data utilities |
| **stock-nse-india** | 236 | Node.js | NSE data + MCP server + GraphQL |
| **nselib** | 140 | Python | 40+ functions including financial results |
| **NseIndiaApi** | 110 | Python | Corporate actions/announcements |
| **BseIndiaApi** | 58 | — | BSE market data + announcements |
| **Indian-Stock-Market-API** | 38 | — | NSE/BSE via Yahoo Finance |
| **screener-scraper-pro** | Low | TypeScript | Scrapes Screener.in |
| **stock-scraper** (pulkitv) | Low | Python | Scraper with GUI, supports concall transcripts |
| **indian-stock-screener** | Low | Python | Sources from NSE/BSE primary filings |

**Notable:** `stock-nse-india` (Node.js) comes with a REST API server, GraphQL interface, CLI tool, **MCP server for AI assistants**, and Docker support. Worth evaluating as an infrastructure component.

---

## 13. Assembled Stack for Indian Dexter

### Financial Search Subagent
| Data Need | Source | Method | Reliability |
|---|---|---|---|
| Financial statements | `yfinance` → `nselib` → BSE XBRL | Python libs + scraper | Medium → High |
| Quarterly results | BSE XBRL (structured) | Scraper + XBRL parser | High |
| Promoter holding/pledging | NSE XBRL archives | XBRL parser | High |
| Insider trades | BSE web form | Playwright scraper | Medium |
| Bulk/block deals | `nselib` | Python | Medium |
| Analyst estimates | Wisesheets → Trendlyne scraping | Sheets add-on / scraper | Low-Medium |

### Filings Reader Subagent
| Data Need | Source | Method |
|---|---|---|
| Annual reports (MD&A, Director's Report) | BSE company pages / Screener.in | PDF download + pdfplumber + LLM extraction |
| Quarterly results filings | BSE XBRL | XBRL parsing |
| MCA filings | MCA21 / Tofler | Limited access |

### Earnings Call Subagent (New — doesn't exist in US Dexter)
| Data Need | Source | Method |
|---|---|---|
| Transcripts | Screener.in | Scraper + PDF parsing |
| Audio/Video | YouTube | yt-dlp + Whisper |

### Market Data Subagent
| Data Need | Source | Method |
|---|---|---|
| Prices | Kite Connect or Dhan API | REST API |
| News/reaction | GNews or NewsAPI + web search | REST API |
| Macro context | MoSPI API | REST API |

---

## 14. India vs. US Comparison

| Dimension | US Dexter | Indian Dexter |
|---|---|---|
| Data sources | 1 primary API (Financial Datasets) | 5-7 sources stitched together |
| API calls | Clean REST endpoints | Mix of APIs, scrapers, XBRL parsers, PDF extractors |
| Data reliability | High (stable APIs) | Medium (scrapers break, exchanges block) |
| Caching importance | Nice-to-have | Critical (reduces scraping load, avoids rate limits) |
| Error handling | Standard | Retry logic, fallback cascades, session management |
| Ticker resolution | Simple (NVDA) | Complex (BSE code ↔ NSE symbol ↔ ISIN mapping) |
| Filing format | HTML/XBRL (machine-readable) | PDF (annual) + XBRL (quarterly) |
| Analyst estimates | Commodity data (free APIs) | Hardest gap — no clean free source |
| Unique concepts | — | Promoter holding, pledging, standalone vs. consolidated, FY notation (Apr-Mar) |
| Subagent count | 3 | 4 (add Earnings Call subagent) |
| Eval dataset | US companies, US GAAP terms | Entirely new — Ind-AS terms, FY notation, group structures |

---

## 15. The Startup Opportunity

This research reveals a massive structural gap:

1. **Rich data exists** — Tijori, Trendlyne, Screener, MoneyControl all have incredible data
2. **None expose it via API** — all locked behind web interfaces
3. **Broker APIs exist** but only cover price/trading data
4. **Open source libraries scrape exchange websites** — fragile and incomplete
5. **Global APIs have uncertain Indian coverage** for fundamentals
6. **Government APIs (MoSPI, RBI) cover macro data** excellently but not company-level

**The company that builds a clean REST API bundling Indian financials + filings + estimates + insider trades + corporate actions into one developer-friendly endpoint would fill a gap that hundreds of developers are currently solving with fragile scrapers.**

---

## Data Sources Referenced

- BSE India: bseindia.com
- NSE India: nseindia.com
- MCA21: mca.gov.in
- SEBI: sebi.gov.in
- Screener.in: screener.in
- Trendlyne: trendlyne.com
- Tijori Finance: tijorifinance.com
- yfinance: github.com/ranaroussi/yfinance
- nselib: pypi.org/project/nselib/
- jugaad-data: pypi.org/project/jugaad-data/
- EODHD: eodhd.com
- Alpha Vantage: alphavantage.co
- FMP: financialmodelingprep.com
- Wisesheets: wisesheets.io
- Kite Connect: kite.trade
- MoSPI: mospi.gov.in
- RBI DBIE: data.rbi.org.in
