"""
Test NSE India's undocumented APIs for Vimta Labs (VIMTALABS).

NSE requires cookie-based session management:
1. First hit the NSE homepage to establish a session and get cookies.
2. Then use those cookies for all subsequent API calls.

KEY TECHNICAL LEARNINGS:
- NSE sits behind Akamai CDN. Homepage may return 403 but still sets cookies.
- Responses are brotli-compressed. The `brotli` Python library MUST be installed.
  When it is, httpx transparently decompresses, and resp.json() just works.
- Accept-Encoding: gzip, deflate, br MUST be sent (NSE expects a real browser).
- Referer header MUST be set to https://www.nseindia.com/ for API calls.
- Rate limiting kicks in if you hit endpoints too fast. 1-2s delay between calls.
- The /api/corporate-shareholding-quarter endpoint returns 404 -- shareholding data
  is instead embedded inside the /api/top-corp-info response.

Endpoints tested:
1. quote_data        -- price, volume, PE, 52-week range, pre-open market
2. trade_info        -- delivery %, market depth, bid/ask, VaR margin
3. corporate_info    -- announcements, board meetings, shareholding, financials
4. financial_results -- quarterly results for ALL equities (bulk endpoint)
5. pit_disclosures   -- insider/PIT trading filings (SAST reg 7(2))

Dependencies: pip install httpx brotli
"""

import httpx
import json
import time
import sys
import gzip
import zlib
from datetime import datetime

try:
    import brotli
    HAS_BROTLI = True
except ImportError:
    HAS_BROTLI = False


SYMBOL = "VIMTALABS"

ENDPOINTS = {
    "quote_data": {
        "url": f"https://www.nseindia.com/api/quote-equity?symbol={SYMBOL}",
        "description": "Core quote data -- price, volume, PE, book value, 52-week range",
        "key_fields": [
            "info.symbol, info.companyName, info.industry, info.isin, info.listingDate",
            "metadata.pdSymbolPe, metadata.pdSectorPe",
            "priceInfo.lastPrice, priceInfo.change, priceInfo.pChange",
            "priceInfo.open, priceInfo.close, priceInfo.vwap",
            "priceInfo.weekHighLow.min/max (52-week range with dates)",
            "priceInfo.intraDayHighLow.min/max",
            "priceInfo.upperCP, priceInfo.lowerCP (circuit limits)",
            "securityInfo.faceValue, securityInfo.issuedSize",
            "industryInfo.macro/sector/industry/basicIndustry",
            "preOpenMarket.preopen[] (price, buyQty, sellQty, iep flag)",
        ],
    },
    "trade_info": {
        "url": f"https://www.nseindia.com/api/quote-equity?symbol={SYMBOL}&section=trade_info",
        "description": "Trade info -- delivery %, market depth, bid/ask quantities",
        "key_fields": [
            "securityWiseDP.quantityTraded, deliveryQuantity, deliveryToTradedQuantity",
            "marketDeptOrderBook.bid[]/ask[] (5-level depth, price + quantity)",
            "marketDeptOrderBook.totalBuyQuantity, totalSellQuantity",
            "marketDeptOrderBook.tradeInfo.totalTradedVolume (in lakhs)",
            "marketDeptOrderBook.tradeInfo.totalTradedValue (in crores)",
            "marketDeptOrderBook.tradeInfo.totalMarketCap (in crores)",
            "marketDeptOrderBook.tradeInfo.ffmc (free-float market cap)",
            "marketDeptOrderBook.tradeInfo.impactCost",
            "marketDeptOrderBook.tradeInfo.cmDailyVolatility, cmAnnualVolatility",
            "marketDeptOrderBook.valueAtRisk.securityVar, varMargin, applicableMargin",
            "bulkBlockDeals[] (Session I, Session II)",
        ],
    },
    "corporate_info": {
        "url": f"https://www.nseindia.com/api/top-corp-info?symbol={SYMBOL}&market=equities",
        "description": "Corporate info -- announcements, board meetings, shareholding, financials (ALL IN ONE)",
        "key_fields": [
            "latest_announcements.data[] (symbol, desc, attchmntFile)",
            "corporate_actions.data[] (symbol, subject, exDate)",
            "shareholdings_patterns.data.{quarter}[] (Promoter %, Public %, Employee Trust %)",
            "financial_results.data[] (13 keys per quarter result)",
            "borad_meeting.data[] (symbol, purpose, meetingdate)",
        ],
    },
    "financial_results": {
        "url": "https://www.nseindia.com/api/corporates-financial-results?index=equities&period=Quarterly",
        "description": "Financial results -- quarterly P&L for ALL equities (bulk: ~3800 records)",
        "key_fields": [
            "[] array of objects, each with:",
            "  symbol, companyName, industry, isin",
            "  period, financialYear, fromDate, toDate",
            "  audited (Un-Audited/Audited), consolidated (Yes/No)",
            "  filingDate, broadCastDate",
            "  resultDetailedDataLink (URL to full XBRL/PDF result)",
            "NOTE: This is a bulk endpoint for ALL equities. Filter by symbol client-side.",
        ],
    },
    "pit_disclosures": {
        "url": f"https://www.nseindia.com/api/corporates-pit?symbol={SYMBOL}",
        "description": "Insider/PIT disclosures -- SAST and insider trading filings",
        "key_fields": [
            "acqNameList[] (list of all insider names who have filed)",
            "data[] array of filings, each with:",
            "  acqName, personCategory (Promoters/KMP/Director)",
            "  tdpTransactionType (Buy/Sell)",
            "  befAcqSharesNo/befAcqSharesPer (before transaction)",
            "  afterAcqSharesNo/afterAcqSharesPer (after transaction)",
            "  secAcq (shares acquired), secVal (transaction value)",
            "  acqMode (Market/Gift/Off Market)",
            "  acqfromDt, acqtoDt, intimDt (dates)",
            "  xbrl (link to XBRL filing on nsearchives)",
        ],
    },
}

SEPARATOR = "=" * 80


def decompress_response(resp):
    """
    Manually decompress the response body based on Content-Encoding header.
    With brotli installed, httpx usually handles this transparently, but
    we keep this as a fallback.
    """
    encoding = resp.headers.get("content-encoding", "").lower()
    raw = resp.content

    if not encoding or encoding == "identity":
        return raw
    if encoding == "br":
        if HAS_BROTLI:
            return brotli.decompress(raw)
        raise RuntimeError("Brotli-encoded response but brotli library not installed")
    if encoding == "gzip":
        return gzip.decompress(raw)
    if encoding == "deflate":
        return zlib.decompress(raw)
    return raw


def parse_response_json(resp):
    """
    Parse JSON from response. Tries httpx's built-in decoder first,
    then falls back to manual decompression + decode.
    Returns (data, None) on success or (None, error_string) on failure.
    """
    try:
        return resp.json(), None
    except (json.JSONDecodeError, UnicodeDecodeError):
        pass

    try:
        decompressed = decompress_response(resp)
        text = decompressed.decode("utf-8")
        return json.loads(text), None
    except Exception as e:
        return None, str(e)


def truncate(obj, max_depth=3, max_items=5, current_depth=0):
    """Recursively truncate a nested data structure for readable preview."""
    if current_depth >= max_depth:
        if isinstance(obj, dict):
            return f"{{...{len(obj)} keys...}}"
        if isinstance(obj, list):
            return f"[...{len(obj)} items...]"
        return obj

    if isinstance(obj, dict):
        items = list(obj.items())[:max_items]
        result = {}
        for k, v in items:
            result[k] = truncate(v, max_depth, max_items, current_depth + 1)
        if len(obj) > max_items:
            result[f"...(+{len(obj) - max_items} more keys)"] = "..."
        return result

    if isinstance(obj, list):
        if len(obj) == 0:
            return []
        items = obj[:max_items]
        result = [truncate(item, max_depth, max_items, current_depth + 1) for item in items]
        if len(obj) > max_items:
            result.append(f"...(+{len(obj) - max_items} more items)")
        return result

    return obj


def print_data_summary(data, endpoint_name):
    """Print a structured summary of the response data."""
    if isinstance(data, dict):
        print(f"\n  Top-level keys ({len(data)}): {list(data.keys())}")
        print(f"\n  Data preview (truncated):")
        preview = truncate(data, max_depth=3, max_items=4)
        formatted = json.dumps(preview, indent=4, default=str)
        for line in formatted[:3000].split("\n"):
            print(f"  {line}")
    elif isinstance(data, list):
        print(f"\n  Response is a list with {len(data)} items")
        if len(data) > 0:
            first = data[0]
            if isinstance(first, dict):
                print(f"  First item keys ({len(first)}): {list(first.keys())}")
            print(f"\n  First item preview:")
            preview = truncate(first, max_depth=3, max_items=5)
            formatted = json.dumps(preview, indent=4, default=str)
            for line in formatted[:2000].split("\n"):
                print(f"  {line}")
    else:
        print(f"\n  Response type: {type(data).__name__}")
        print(f"  Value: {str(data)[:500]}")


def extract_vimtalabs_highlights(endpoint_name, data):
    """Extract and print key VIMTALABS-specific data points."""
    print(f"\n  --- Key {SYMBOL} Data Points ---")

    if endpoint_name == "quote_data" and isinstance(data, dict):
        price = data.get("priceInfo", {})
        meta = data.get("metadata", {})
        info = data.get("info", {})
        sec = data.get("securityInfo", {})
        wk = price.get("weekHighLow", {})
        print(f"  Company:         {info.get('companyName')}")
        print(f"  ISIN:            {info.get('isin')}")
        print(f"  Industry:        {info.get('industry')}")
        print(f"  Last Price:      Rs {price.get('lastPrice')}")
        print(f"  Change:          {price.get('change')} ({price.get('pChange', 0):.2f}%)")
        print(f"  Open/Close:      {price.get('open')} / {price.get('close')}")
        print(f"  VWAP:            {price.get('vwap')}")
        print(f"  52-Week Low:     {wk.get('min')} ({wk.get('minDate')})")
        print(f"  52-Week High:    {wk.get('max')} ({wk.get('maxDate')})")
        print(f"  PE Ratio:        {meta.get('pdSymbolPe')}  (Sector PE: {meta.get('pdSectorPe')})")
        print(f"  Face Value:      Rs {sec.get('faceValue')}")
        print(f"  Issued Shares:   {sec.get('issuedSize'):,}" if sec.get('issuedSize') else "")

    elif endpoint_name == "trade_info" and isinstance(data, dict):
        dp = data.get("securityWiseDP", {})
        ti = data.get("marketDeptOrderBook", {}).get("tradeInfo", {})
        var = data.get("marketDeptOrderBook", {}).get("valueAtRisk", {})
        print(f"  Qty Traded:      {dp.get('quantityTraded'):,}" if dp.get('quantityTraded') else "")
        print(f"  Delivery Qty:    {dp.get('deliveryQuantity'):,}" if dp.get('deliveryQuantity') else "")
        print(f"  Delivery %:      {dp.get('deliveryToTradedQuantity')}%")
        print(f"  Total Value:     Rs {ti.get('totalTradedValue')} Cr")
        print(f"  Market Cap:      Rs {ti.get('totalMarketCap')} Cr")
        print(f"  FFMC:            Rs {ti.get('ffmc'):.2f} Cr" if ti.get('ffmc') else "")
        print(f"  Impact Cost:     {ti.get('impactCost')}")
        print(f"  Daily Volatility:{ti.get('cmDailyVolatility')}%")
        print(f"  Annual Volatility:{ti.get('cmAnnualVolatility')}%")
        print(f"  VaR Margin:      {var.get('applicableMargin')}%")

    elif endpoint_name == "corporate_info" and isinstance(data, dict):
        shp = data.get("shareholdings_patterns", {}).get("data", {})
        if shp:
            latest_q = list(shp.keys())[-1] if shp else "N/A"
            print(f"  Shareholding quarters available: {list(shp.keys())}")
            if latest_q in shp:
                print(f"  Latest ({latest_q}):")
                for entry in shp[latest_q]:
                    for k, v in entry.items():
                        print(f"    {k}: {v.strip()}%")

        bm = data.get("borad_meeting", {}).get("data", [])
        if bm:
            print(f"  Upcoming/Recent Board Meetings:")
            for m in bm[:3]:
                print(f"    {m.get('meetingdate')}: {m.get('purpose', '')[:80]}...")

    elif endpoint_name == "financial_results" and isinstance(data, list):
        # Filter for VIMTALABS
        vimta = [r for r in data if r.get("symbol") == SYMBOL]
        print(f"  Total records in bulk response: {len(data)}")
        print(f"  VIMTALABS records found: {len(vimta)}")
        for r in vimta[:3]:
            print(f"    Period: {r.get('period')} | FY: {r.get('financialYear')} | "
                  f"Filed: {r.get('filingDate')} | Audited: {r.get('audited')}")

    elif endpoint_name == "pit_disclosures" and isinstance(data, dict):
        records = data.get("data", [])
        names = data.get("acqNameList", [])
        print(f"  Total PIT records: {len(records)}")
        print(f"  Insider names: {', '.join(names[:5])}{'...' if len(names) > 5 else ''}")
        for r in records[:3]:
            print(f"    {r.get('acqName'):25s} | {r.get('tdpTransactionType'):4s} | "
                  f"{r.get('secAcq'):>8s} shares | {r.get('acqMode'):10s} | "
                  f"{r.get('acqfromDt')} to {r.get('acqtoDt')}")


def main():
    print(SEPARATOR)
    print(f"  NSE India API Test -- {SYMBOL}")
    print(f"  Timestamp: {datetime.now().isoformat()}")
    print(f"  Brotli support: {'YES' if HAS_BROTLI else 'NO (install with: pip install brotli)'}")
    print(SEPARATOR)

    if not HAS_BROTLI:
        print("\n  FATAL: brotli library is required. NSE returns brotli-compressed responses.")
        print("  Install it:  pip install brotli")
        sys.exit(1)

    # ----------------------------------------------------------------
    # Step 1: Establish session with NSE homepage
    # ----------------------------------------------------------------
    print("\n[STEP 1] Establishing session with NSE India homepage...")
    print("  (NSE uses Akamai CDN -- homepage may return 403 but cookies still work)")

    session = httpx.Client(
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
        },
        follow_redirects=True,
        timeout=30.0,
    )

    try:
        homepage_resp = session.get("https://www.nseindia.com")
        print(f"  Homepage HTTP status: {homepage_resp.status_code}")
        cookies = dict(session.cookies)
        print(f"  Cookies obtained ({len(cookies)}): {list(cookies.keys())}")
        for name, value in cookies.items():
            display_val = value[:40] + "..." if len(value) > 40 else value
            print(f"    {name} = {display_val}")

        if not cookies:
            print("  WARNING: No cookies received. API calls will likely fail.")

    except Exception as e:
        print(f"  FAILED to reach NSE homepage: {e}")
        print("  Cannot proceed without session cookies. Exiting.")
        sys.exit(1)

    print("\n  Waiting 2 seconds before API calls...")
    time.sleep(2)

    # Update headers for API calls
    session.headers.update({
        "Accept": "application/json, text/plain, */*",
        "Referer": "https://www.nseindia.com/",
    })

    # ----------------------------------------------------------------
    # Step 2: Test each API endpoint
    # ----------------------------------------------------------------
    results_summary = {}

    for name, endpoint in ENDPOINTS.items():
        print(f"\n{SEPARATOR}")
        print(f"  ENDPOINT: {name}")
        print(f"  {endpoint['description']}")
        print(f"  URL: {endpoint['url']}")
        print(SEPARATOR)

        try:
            resp = session.get(endpoint["url"])
            status = resp.status_code
            content_encoding = resp.headers.get("content-encoding", "none")
            content_type = resp.headers.get("content-type", "N/A")

            print(f"\n  HTTP Status: {status}")
            print(f"  Content-Type: {content_type}")
            print(f"  Content-Encoding: {content_encoding}")
            print(f"  Response Size: {len(resp.content)} bytes")

            if status == 200:
                data, error = parse_response_json(resp)
                if data is not None:
                    print(f"  JSON parsed: YES")

                    # Key fields documentation
                    print(f"\n  Key fields available:")
                    for field in endpoint.get("key_fields", []):
                        print(f"    - {field}")

                    # Data structure overview
                    print_data_summary(data, name)

                    # VIMTALABS-specific highlights
                    extract_vimtalabs_highlights(name, data)

                    results_summary[name] = {
                        "status": status,
                        "success": True,
                        "data_type": type(data).__name__,
                        "size": len(resp.content),
                    }
                else:
                    print(f"  JSON parsed: NO -- {error}")
                    results_summary[name] = {
                        "status": status,
                        "success": False,
                        "error": f"JSON parse failed: {error}",
                    }

            elif status == 401:
                print(f"  BLOCKED: 401 Unauthorized -- session/cookie expired")
                results_summary[name] = {"status": status, "success": False, "error": "Unauthorized"}

            elif status == 403:
                print(f"  BLOCKED: 403 Forbidden -- WAF block")
                results_summary[name] = {"status": status, "success": False, "error": "Forbidden"}

            elif status == 404:
                print(f"  NOT FOUND: 404 -- endpoint URL has changed")
                results_summary[name] = {"status": status, "success": False, "error": "Not Found"}

            else:
                print(f"  UNEXPECTED: HTTP {status}")
                results_summary[name] = {"status": status, "success": False, "error": f"HTTP {status}"}

        except httpx.TimeoutException:
            print(f"  TIMEOUT after 30s")
            results_summary[name] = {"status": None, "success": False, "error": "Timeout"}

        except Exception as e:
            print(f"  ERROR: {type(e).__name__}: {e}")
            results_summary[name] = {"status": None, "success": False, "error": str(e)}

        time.sleep(1.5)

    # ----------------------------------------------------------------
    # Step 3: Final Summary
    # ----------------------------------------------------------------
    print(f"\n\n{SEPARATOR}")
    print("  RESULTS SUMMARY")
    print(SEPARATOR)

    success_count = sum(1 for r in results_summary.values() if r["success"])
    total = len(results_summary)

    print(f"\n  Endpoints tested: {total}")
    print(f"  Successful (200 + valid JSON): {success_count}/{total}")
    print()

    for name, result in results_summary.items():
        icon = "OK  " if result["success"] else "FAIL"
        code = result["status"] or "N/A"
        if result["success"]:
            detail = f"({result['data_type']}, {result['size']} bytes)"
        else:
            detail = f"({result.get('error', 'Unknown')})"
        print(f"  [{icon}] {name:30s} HTTP {str(code):>4s}  {detail}")

    print(f"\n{SEPARATOR}")

    if success_count == total:
        print("  VERDICT: ALL ENDPOINTS WORKING.")
        print("  NSE cookie-based session management is fully viable for data extraction.")
    elif success_count > 0:
        print(f"  VERDICT: PARTIAL SUCCESS -- {success_count}/{total} endpoints returned data.")
        failed = [n for n, r in results_summary.items() if not r["success"]]
        print(f"  Failed: {', '.join(failed)}")
        print("  Note: shareholding data is available inside corporate_info endpoint.")
    else:
        print("  VERDICT: ALL ENDPOINTS FAILED.")
        print("  NSE may be blocking. Try: VPN, browser automation, or different User-Agent.")

    print()
    print("  TECHNICAL NOTES FOR PRODUCTION USE:")
    print("  1. Install brotli:           pip install brotli")
    print("  2. Session cookies expire:    Re-hit homepage every ~5 minutes")
    print("  3. Rate limiting:             1-2s delay between API calls minimum")
    print("  4. User-Agent must look real: Copy from a real Chrome/Firefox session")
    print("  5. Referer header required:   Set to https://www.nseindia.com/")
    print("  6. Shareholding data:         Use /api/top-corp-info, NOT /api/corporate-shareholding-quarter")
    print("  7. Financial results:         Bulk endpoint for ALL stocks; filter client-side by symbol")
    print(SEPARATOR)

    session.close()


if __name__ == "__main__":
    main()
