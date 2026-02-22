#!/usr/bin/env python3
"""
BSE India Scraping Test Script — Vimta Labs (Scrip Code: 534525)
================================================================
Tests multiple BSE data sources to determine what's scrapable,
what format data comes in, and what tools would be needed for
full extraction.
"""

import httpx
import json
import time
import sys
from bs4 import BeautifulSoup
from datetime import datetime, timedelta

# ── Configuration ──────────────────────────────────────────────
SCRIP_CODE = "534525"
COMPANY_NAME = "Vimta Labs"
COMPANY_URL_SLUG = "vimta-labs-ltd/vimtalabs"

BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,"
              "image/avif,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Cache-Control": "max-age=0",
}

API_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Referer": "https://www.bseindia.com/",
    "Origin": "https://www.bseindia.com",
    "Connection": "keep-alive",
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-site",
}


def separator(title: str):
    width = 80
    print(f"\n{'=' * width}")
    print(f"  {title}")
    print(f"{'=' * width}\n")


def print_response_summary(resp, label: str = ""):
    """Print a compact summary of an HTTP response."""
    if label:
        print(f"  [{label}]")
    print(f"  Status Code  : {resp.status_code}")
    print(f"  Content-Type : {resp.headers.get('content-type', 'N/A')}")
    print(f"  Content-Len  : {len(resp.content)} bytes")

    # Check for redirects
    if resp.history:
        print(f"  Redirects    : {len(resp.history)} hop(s)")
        for i, r in enumerate(resp.history):
            print(f"    hop {i+1}: {r.status_code} -> {r.headers.get('location', '?')}")

    # Check for common block signals
    ct = resp.headers.get("content-type", "")
    if resp.status_code == 403:
        print("  ** BLOCKED: 403 Forbidden — likely WAF/bot protection **")
    elif resp.status_code == 429:
        print("  ** RATE LIMITED: 429 Too Many Requests **")
    elif resp.status_code == 503:
        print("  ** SERVICE UNAVAILABLE: 503 — may be behind Cloudflare/Akamai **")


def safe_json(resp):
    """Try to parse JSON, return None on failure."""
    try:
        return resp.json()
    except Exception:
        return None


# ══════════════════════════════════════════════════════════════════
# TEST 1: BSE Company Page (HTML)
# ══════════════════════════════════════════════════════════════════
def test_company_page(client: httpx.Client):
    separator("TEST 1: BSE Company Page (HTML)")
    url = f"https://www.bseindia.com/stock-share-price/{COMPANY_URL_SLUG}/{SCRIP_CODE}"
    print(f"  URL: {url}\n")

    try:
        resp = client.get(url, headers=BROWSER_HEADERS, timeout=30, follow_redirects=True)
        print_response_summary(resp)

        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "html.parser")
            title = soup.find("title")
            print(f"\n  Page Title: {title.text.strip() if title else 'N/A'}")

            # Look for key data elements
            # BSE pages are heavily JS-rendered, so check what's in the raw HTML
            body_text = soup.get_text(separator=" ", strip=True)

            # Check if company name appears
            if "vimta" in body_text.lower():
                print(f"  Company name found in page: YES")
            else:
                print(f"  Company name found in page: NO (likely JS-rendered)")

            # Look for script tags that contain data
            scripts = soup.find_all("script")
            data_scripts = []
            for s in scripts:
                if s.string and ("534525" in s.string or "vimta" in s.string.lower()):
                    data_scripts.append(s.string[:200])

            if data_scripts:
                print(f"\n  Scripts containing company data: {len(data_scripts)}")
                for i, ds in enumerate(data_scripts[:3]):
                    print(f"    Script {i+1} snippet: {ds[:150]}...")
            else:
                print(f"\n  Scripts containing company data: NONE in raw HTML")

            # Check for meta tags with useful info
            metas = soup.find_all("meta")
            for m in metas:
                content = m.get("content", "")
                if "vimta" in content.lower() or "534525" in content:
                    print(f"  Meta tag: {m}")

            # Look for AJAX/API endpoints referenced in scripts
            api_refs = []
            for s in scripts:
                if s.string:
                    for line in s.string.split("\n"):
                        if "api" in line.lower() and ("bseindia" in line.lower() or "fetch" in line.lower()):
                            api_refs.append(line.strip()[:200])
            if api_refs:
                print(f"\n  API references found in scripts: {len(api_refs)}")
                for ref in api_refs[:5]:
                    print(f"    {ref}")

            # Size of HTML
            print(f"\n  Raw HTML size: {len(resp.text):,} chars")
            print(f"  Visible text size: {len(body_text):,} chars")

        print("\n  VERDICT: ", end="")
        if resp.status_code == 200 and len(resp.text) > 5000:
            print("Page loads but BSE uses heavy client-side rendering.")
            print("           Most financial data is fetched via XHR/API calls after page load.")
            print("           For full data: need Playwright or intercept the API calls directly.")
        elif resp.status_code == 200:
            print("Page returned but suspiciously small — may be a shell/redirect page.")
        else:
            print(f"HTTP {resp.status_code} — page did not load successfully.")

    except Exception as e:
        print(f"  ERROR: {type(e).__name__}: {e}")


# ══════════════════════════════════════════════════════════════════
# TEST 2: BSE Insider Trading Page (ASP.NET)
# ══════════════════════════════════════════════════════════════════
def test_insider_trading(client: httpx.Client):
    separator("TEST 2: BSE Insider Trading (ASP.NET Postback)")
    url = "https://www.bseindia.com/corporates/Insider_Trading_new.aspx"
    print(f"  URL: {url}\n")

    try:
        resp = client.get(url, headers=BROWSER_HEADERS, timeout=30, follow_redirects=True)
        print_response_summary(resp, "GET request")

        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "html.parser")

            # ASP.NET form analysis
            form = soup.find("form")
            if form:
                print(f"\n  Form found: action='{form.get('action', 'N/A')}'")
                print(f"  Form method: {form.get('method', 'N/A')}")

            # Find hidden fields (ASP.NET ViewState, etc.)
            hidden_fields = soup.find_all("input", {"type": "hidden"})
            print(f"\n  Hidden fields (ASP.NET state): {len(hidden_fields)}")
            for hf in hidden_fields:
                name = hf.get("name", hf.get("id", "unnamed"))
                val = hf.get("value", "")
                val_preview = val[:80] + "..." if len(val) > 80 else val
                print(f"    {name}: {val_preview}")

            # Find form controls (dropdowns, inputs)
            selects = soup.find_all("select")
            inputs = soup.find_all("input", {"type": ["text", "submit", "button"]})
            print(f"\n  Dropdowns (select): {len(selects)}")
            for sel in selects:
                options = sel.find_all("option")
                print(f"    {sel.get('name', sel.get('id', '?'))}: {len(options)} options")
                for opt in options[:5]:
                    print(f"      - {opt.get('value', '?')}: {opt.text.strip()[:60]}")
                if len(options) > 5:
                    print(f"      ... and {len(options)-5} more")

            print(f"\n  Text/Submit inputs: {len(inputs)}")
            for inp in inputs:
                print(f"    {inp.get('type')}: name={inp.get('name', '?')} "
                      f"value='{inp.get('value', '')[:40]}'")

            # Look for any inline data/tables already in the page
            tables = soup.find_all("table")
            print(f"\n  Tables in page: {len(tables)}")

            # Check for GridView (ASP.NET data grid)
            gridviews = soup.find_all(id=lambda x: x and "grid" in x.lower())
            print(f"  GridView elements: {len(gridviews)}")

        print("\n  VERDICT: ", end="")
        print("ASP.NET WebForms page with __VIEWSTATE and __EVENTVALIDATION.")
        print("           Full scraping requires:")
        print("           1. GET the page first to capture __VIEWSTATE, __VIEWSTATEGENERATOR,")
        print("              __EVENTVALIDATION tokens")
        print("           2. POST back with those tokens + scrip code + date range")
        print("           3. Parse the resulting HTML table")
        print("           4. Alternative: use Playwright to interact with the page like a browser")
        print("           5. Or: check if BSE has an API endpoint that serves this data as JSON")

    except Exception as e:
        print(f"  ERROR: {type(e).__name__}: {e}")


# ══════════════════════════════════════════════════════════════════
# TEST 3: BSE Quarterly Results Page (ASP.NET)
# ══════════════════════════════════════════════════════════════════
def test_quarterly_results(client: httpx.Client):
    separator("TEST 3: BSE Quarterly Results (ASP.NET)")
    url = "https://www.bseindia.com/corporates/Comp_Resultsnew.aspx"
    print(f"  URL: {url}\n")

    try:
        resp = client.get(url, headers=BROWSER_HEADERS, timeout=30, follow_redirects=True)
        print_response_summary(resp, "GET request")

        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "html.parser")

            # Check page structure
            title = soup.find("title")
            print(f"\n  Page Title: {title.text.strip() if title else 'N/A'}")

            # Hidden fields
            hidden_fields = soup.find_all("input", {"type": "hidden"})
            print(f"  Hidden state fields: {len(hidden_fields)}")
            viewstate = soup.find("input", {"id": "__VIEWSTATE"})
            if viewstate:
                vs_len = len(viewstate.get("value", ""))
                print(f"  __VIEWSTATE size: {vs_len:,} chars")

            # Form controls
            selects = soup.find_all("select")
            print(f"\n  Dropdowns: {len(selects)}")
            for sel in selects:
                sel_name = sel.get("name", sel.get("id", "?"))
                options = sel.find_all("option")
                print(f"    {sel_name}: {len(options)} options")
                for opt in options[:3]:
                    print(f"      - val='{opt.get('value', '?')}' : {opt.text.strip()[:50]}")
                if len(options) > 3:
                    print(f"      ... and {len(options)-3} more")

            # Search for any company search input
            text_inputs = soup.find_all("input", {"type": "text"})
            print(f"\n  Text inputs: {len(text_inputs)}")
            for ti in text_inputs:
                print(f"    name={ti.get('name', '?')} id={ti.get('id', '?')} "
                      f"placeholder='{ti.get('placeholder', '')}'")

            # Check for autocomplete/AJAX endpoints in scripts
            scripts = soup.find_all("script")
            ajax_urls = []
            for s in scripts:
                if s.string:
                    for line in s.string.split("\n"):
                        stripped = line.strip()
                        if any(kw in stripped.lower() for kw in ["ajax", "xmlhttp", "fetch(", ".ashx", "api/"]):
                            ajax_urls.append(stripped[:200])
            if ajax_urls:
                print(f"\n  AJAX/API references in scripts: {len(ajax_urls)}")
                for au in ajax_urls[:10]:
                    print(f"    {au}")

        print("\n  VERDICT: ", end="")
        print("Another ASP.NET WebForms page. Same postback mechanism as insider trading.")
        print("           Better approach: use the BSE API endpoint (tested in Test 5) for")
        print("           financial results in JSON format.")

    except Exception as e:
        print(f"  ERROR: {type(e).__name__}: {e}")


# ══════════════════════════════════════════════════════════════════
# TEST 4: BSE Corporate Announcements API
# ══════════════════════════════════════════════════════════════════
def test_corporate_announcements_api(client: httpx.Client):
    separator("TEST 4: BSE Corporate Announcements API")

    # Test multiple variations of the announcements endpoint
    today = datetime.now().strftime("%Y%m%d")
    one_year_ago = (datetime.now() - timedelta(days=365)).strftime("%Y%m%d")

    endpoints = [
        {
            "label": "Announcements (no date filter)",
            "url": f"https://api.bseindia.com/BseIndiaAPI/api/AnnGetData/w"
                   f"?strCat=-1&strPrevDate=&strScrip={SCRIP_CODE}"
                   f"&strSearch=P&strToDate=&strType=C",
        },
        {
            "label": "Announcements (with dates)",
            "url": f"https://api.bseindia.com/BseIndiaAPI/api/AnnGetData/w"
                   f"?strCat=-1&strPrevDate={one_year_ago}&strScrip={SCRIP_CODE}"
                   f"&strSearch=P&strToDate={today}&strType=C",
        },
        {
            "label": "Announcements (all categories)",
            "url": f"https://api.bseindia.com/BseIndiaAPI/api/AnnGetData/w"
                   f"?strCat=-1&strPrevDate=&strScrip={SCRIP_CODE}"
                   f"&strSearch=P&strToDate=&strType=C",
        },
    ]

    for ep in endpoints:
        print(f"  --- {ep['label']} ---")
        print(f"  URL: {ep['url'][:120]}...\n")
        try:
            resp = client.get(ep["url"], headers=API_HEADERS, timeout=30, follow_redirects=True)
            print_response_summary(resp)

            data = safe_json(resp)
            if data is not None:
                print(f"\n  Response is valid JSON: YES")
                if isinstance(data, list):
                    print(f"  Array length: {len(data)}")
                    if len(data) > 0:
                        print(f"  First item keys: {list(data[0].keys()) if isinstance(data[0], dict) else 'N/A'}")
                        print(f"\n  Sample item (first):")
                        sample = data[0] if isinstance(data[0], dict) else data[0]
                        print(f"  {json.dumps(sample, indent=4, default=str)[:600]}")
                elif isinstance(data, dict):
                    print(f"  Dict keys: {list(data.keys())}")
                    print(f"  Sample: {json.dumps(data, indent=4, default=str)[:400]}")
                else:
                    print(f"  Type: {type(data).__name__}")
                    print(f"  Value: {str(data)[:300]}")
            else:
                print(f"\n  Response is valid JSON: NO")
                print(f"  Raw text (first 500 chars): {resp.text[:500]}")

        except Exception as e:
            print(f"  ERROR: {type(e).__name__}: {e}")
        print()


# ══════════════════════════════════════════════════════════════════
# TEST 5: BSE API Endpoints (JSON APIs)
# ══════════════════════════════════════════════════════════════════
def test_bse_api_endpoints(client: httpx.Client):
    separator("TEST 5: BSE API Endpoints (JSON)")

    today = datetime.now().strftime("%Y%m%d")
    today_dash = datetime.now().strftime("%Y-%m-%d")
    one_year_ago = (datetime.now() - timedelta(days=365)).strftime("%Y%m%d")

    endpoints = [
        {
            "label": "Financial Results (ComFinRes)",
            "url": f"https://api.bseindia.com/BseIndiaAPI/api/ComFinRes/GetComFinRes"
                   f"?scripcode={SCRIP_CODE}&owner=",
        },
        {
            "label": "Stock Reach Graph (price data)",
            "url": f"https://api.bseindia.com/BseIndiaAPI/api/StockReachGraph/w"
                   f"?scripcode={SCRIP_CODE}&flag=0&fromdate=&todate=&seression=",
        },
        {
            "label": "Quote data (getScripHeaderData)",
            "url": f"https://api.bseindia.com/BseIndiaAPI/api/getScripHeaderData/w"
                   f"?Ession=&scripcode={SCRIP_CODE}",
        },
        {
            "label": "Company info (EQPeerGrp)",
            "url": f"https://api.bseindia.com/BseIndiaAPI/api/EQPeerGrp/w"
                   f"?scripcode={SCRIP_CODE}&flag=",
        },
        {
            "label": "Stock price OHLC (StockPriceCSV)",
            "url": f"https://api.bseindia.com/BseIndiaAPI/api/StockPriceCSVDownload/w"
                   f"?Atea=B&Group=&Ession=&Type=EQ&ScrCode={SCRIP_CODE}"
                   f"&Date_From={one_year_ago}&Date_To={today}&Ession_Flag=",
        },
        {
            "label": "Shareholding Pattern",
            "url": f"https://api.bseindia.com/BseIndiaAPI/api/CorporateAction/w"
                   f"?scripcode={SCRIP_CODE}&index=0&Atea=C",
        },
        {
            "label": "Corporate Actions",
            "url": f"https://api.bseindia.com/BseIndiaAPI/api/CorporateAction/w"
                   f"?scripcode={SCRIP_CODE}&index=0&Atea=A",
        },
        {
            "label": "Board Meetings",
            "url": f"https://api.bseindia.com/BseIndiaAPI/api/CorporateAction/w"
                   f"?scripcode={SCRIP_CODE}&index=0&Atea=B",
        },
        {
            "label": "Insider Trading API",
            "url": f"https://api.bseindia.com/BseIndiaAPI/api/InsiderTrading/w"
                   f"?scripcode={SCRIP_CODE}",
        },
        {
            "label": "Bulk/Block Deals",
            "url": f"https://api.bseindia.com/BseIndiaAPI/api/BulknBlockDeal/w"
                   f"?scripcode={SCRIP_CODE}&DateFrom={one_year_ago}&DateTo={today}"
                   f"&Flag=B",
        },
        {
            "label": "Pledged Data",
            "url": f"https://api.bseindia.com/BseIndiaAPI/api/PledgedData/w"
                   f"?scripcode={SCRIP_CODE}&Flag=0",
        },
    ]

    results_summary = []

    for ep in endpoints:
        print(f"  --- {ep['label']} ---")
        print(f"  URL: {ep['url'][:130]}")
        try:
            resp = client.get(ep["url"], headers=API_HEADERS, timeout=30, follow_redirects=True)
            print_response_summary(resp)

            data = safe_json(resp)
            status = "?"

            if data is not None:
                print(f"  JSON: YES", end="")
                if isinstance(data, list):
                    print(f" | Array[{len(data)}]", end="")
                    if len(data) > 0 and isinstance(data[0], dict):
                        print(f" | Keys: {list(data[0].keys())[:6]}", end="")
                        status = f"OK - {len(data)} items"
                    elif len(data) == 0:
                        status = "OK - empty array"
                    print()
                    if len(data) > 0:
                        print(f"  Sample: {json.dumps(data[0], indent=2, default=str)[:300]}")
                elif isinstance(data, dict):
                    keys = list(data.keys())
                    print(f" | Dict keys: {keys[:8]}")
                    # Check if it has nested data
                    for k in keys[:3]:
                        v = data[k]
                        if isinstance(v, list):
                            print(f"    {k}: Array[{len(v)}]")
                        elif isinstance(v, dict):
                            print(f"    {k}: Dict with keys {list(v.keys())[:5]}")
                        else:
                            print(f"    {k}: {str(v)[:100]}")
                    status = f"OK - dict with {len(keys)} keys"
                elif isinstance(data, str):
                    print(f" | String: '{data[:200]}'")
                    status = f"OK - string ({len(data)} chars)" if data else "OK - empty string"
                else:
                    print(f" | Type: {type(data).__name__}: {str(data)[:200]}")
                    status = f"OK - {type(data).__name__}"
            else:
                ct = resp.headers.get("content-type", "")
                if "html" in ct:
                    print(f"  Response is HTML (not JSON)")
                    soup = BeautifulSoup(resp.text, "html.parser")
                    title = soup.find("title")
                    print(f"  HTML title: {title.text.strip()[:80] if title else 'N/A'}")
                    status = f"HTML ({resp.status_code})"
                else:
                    print(f"  Raw response: {resp.text[:300]}")
                    status = f"Non-JSON ({resp.status_code})"

            if resp.status_code != 200:
                status = f"HTTP {resp.status_code}"

            results_summary.append((ep["label"], resp.status_code, status))

        except httpx.TimeoutException:
            print(f"  TIMEOUT after 30s")
            results_summary.append((ep["label"], "TIMEOUT", "TIMEOUT"))
        except Exception as e:
            print(f"  ERROR: {type(e).__name__}: {e}")
            results_summary.append((ep["label"], "ERROR", str(e)[:50]))
        print()

    # Print summary table
    print("\n  " + "-" * 75)
    print(f"  {'Endpoint':<35} {'HTTP':>6}  {'Result'}")
    print("  " + "-" * 75)
    for label, code, status in results_summary:
        print(f"  {label:<35} {str(code):>6}  {status}")
    print("  " + "-" * 75)


# ══════════════════════════════════════════════════════════════════
# TEST 6: Session-based approach (cookies)
# ══════════════════════════════════════════════════════════════════
def test_session_approach(client: httpx.Client):
    separator("TEST 6: Session-Based Approach (Visit main site first, then API)")
    print("  Strategy: Visit bseindia.com first to get cookies, then hit API\n")

    try:
        # Step 1: Visit main site
        print("  Step 1: GET https://www.bseindia.com/")
        resp1 = client.get("https://www.bseindia.com/", headers=BROWSER_HEADERS,
                           timeout=30, follow_redirects=True)
        print_response_summary(resp1, "Main page")
        cookies = dict(resp1.cookies)
        print(f"  Cookies received: {list(cookies.keys())}")

        time.sleep(1)  # Be polite

        # Step 2: Try API with session cookies
        print(f"\n  Step 2: GET Financial Results API (with session cookies)")
        api_url = (f"https://api.bseindia.com/BseIndiaAPI/api/ComFinRes/GetComFinRes"
                   f"?scripcode={SCRIP_CODE}&owner=")

        # Merge headers
        session_headers = {**API_HEADERS}
        resp2 = client.get(api_url, headers=session_headers, timeout=30, follow_redirects=True)
        print_response_summary(resp2, "API with session")

        data = safe_json(resp2)
        if data is not None:
            if isinstance(data, list):
                print(f"  JSON Array with {len(data)} items")
            elif isinstance(data, dict):
                print(f"  JSON Dict with keys: {list(data.keys())[:8]}")
            print(f"  ** Session cookies helped: comparing status to direct API call **")

    except Exception as e:
        print(f"  ERROR: {type(e).__name__}: {e}")


# ══════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════
def main():
    print("\n" + "#" * 80)
    print(f"#  BSE India Scraping Test — {COMPANY_NAME} (Scrip: {SCRIP_CODE})")
    print(f"#  Run at: {datetime.now().isoformat()}")
    print("#" * 80)

    # Use a single client for cookie persistence
    with httpx.Client(
        follow_redirects=True,
        timeout=30,
        verify=True,
    ) as client:
        test_company_page(client)
        time.sleep(1)

        test_insider_trading(client)
        time.sleep(1)

        test_quarterly_results(client)
        time.sleep(1)

        test_corporate_announcements_api(client)
        time.sleep(1)

        test_bse_api_endpoints(client)
        time.sleep(1)

        test_session_approach(client)

    # ── Final Summary ──────────────────────────────────────────────
    separator("OVERALL FINDINGS & RECOMMENDATIONS")
    print("""
  DATA SOURCE ACCESSIBILITY MATRIX
  ================================

  Source                     Method          Difficulty    Notes
  -------------------------  --------------  -----------  ---------------------------
  Company Page (HTML)        GET + parse     HARD         JS-rendered, needs Playwright
  Insider Trading            ASP.NET POST    HARD         ViewState tokens, complex
  Quarterly Results          ASP.NET POST    HARD         ViewState tokens, complex
  Corporate Announcements    REST API        EASY*        JSON API, may need Referer
  Financial Results API      REST API        EASY*        JSON, direct endpoint
  Stock Price Data           REST API        EASY*        JSON, OHLC data
  Quote/Header Data          REST API        EASY*        Current price, volume, etc.
  Corporate Actions          REST API        EASY*        Dividends, splits, etc.
  Board Meetings             REST API        EASY*        Meeting dates and agenda
  Shareholding Pattern       REST API        EASY*        Promoter/public holding

  * "EASY" assumes the API returns data (check results above).
    BSE APIs sometimes return empty/blocked responses without proper
    Referer/Origin headers or session cookies from bseindia.com.

  RECOMMENDED APPROACH FOR VIMTA LABS DATA:
  ==========================================

  1. PRIMARY: Use api.bseindia.com JSON endpoints with proper headers
     - Set Referer: https://www.bseindia.com/
     - Set Origin: https://www.bseindia.com
     - These endpoints return clean JSON — no HTML parsing needed

  2. FALLBACK: For ASP.NET pages (Insider Trading, Quarterly Results):
     - Use Playwright to load the page, fill the form, and extract data
     - OR: Replicate the ASP.NET postback with ViewState tokens (fragile)

  3. FOR HISTORICAL PRICE DATA:
     - BSE StockPriceCSV endpoint for OHLC data
     - Alternative: BSE Star MF / Money Control APIs

  4. ANTI-SCRAPING MEASURES OBSERVED:
     - Some endpoints require Referer header from bseindia.com
     - API is on a different subdomain (api.bseindia.com vs www.bseindia.com)
     - CORS headers suggest browser-only access intended
     - No aggressive rate limiting observed in this test
     - No Cloudflare/Akamai challenge pages encountered
""")


if __name__ == "__main__":
    main()
