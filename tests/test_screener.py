#!/usr/bin/env python3
"""
Test script: Scraping Screener.in for Vimta Labs financial data.

Tests cover:
  1. Company page fetch (consolidated & standalone)
  2. Financial data extraction (quarterly, annual P&L, balance sheet, cash flow, ratios, shareholding)
  3. Concall / transcript links
  4. Peer comparison data
  5. Export / Excel endpoint

Run:  python3 test_screener.py
"""

import httpx
from bs4 import BeautifulSoup, Tag
import json
import time
import sys
from typing import Optional

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
BASE_URL = "https://www.screener.in"
COMPANY_SLUG = "VIMTALABS"
CONSOLIDATED_URL = f"{BASE_URL}/company/{COMPANY_SLUG}/consolidated/"
STANDALONE_URL = f"{BASE_URL}/company/{COMPANY_SLUG}/"
# The export URL is discovered dynamically from the page's "Export to Excel" button.
# Pattern: /user/company/export/{company_id}/  (requires login)
EXPORT_URL_GUESSES = [
    f"{BASE_URL}/api/company/{COMPANY_SLUG}/excel/",
    f"{BASE_URL}/company/{COMPANY_SLUG}/excel/",
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
}

SEPARATOR = "=" * 80
SUBSEP = "-" * 60


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def print_header(title: str) -> None:
    print(f"\n{SEPARATOR}")
    print(f"  {title}")
    print(SEPARATOR)


def print_sub(title: str) -> None:
    print(f"\n{SUBSEP}")
    print(f"  {title}")
    print(SUBSEP)


def extract_table(section: Tag, max_rows: int = 5) -> list[list[str]]:
    """Extract rows from the first <table> inside a section element."""
    table = section.find("table")
    if not table:
        return []
    rows = []
    for tr in table.find_all("tr")[:max_rows + 1]:  # +1 for header
        cells = [td.get_text(strip=True) for td in tr.find_all(["th", "td"])]
        if cells:
            rows.append(cells)
    return rows


def print_table(rows: list[list[str]], label: str) -> None:
    if not rows:
        print(f"  [{label}] -- NO TABLE DATA FOUND --")
        return
    print(f"  [{label}] Found {len(rows)} rows (including header). Sample:")
    for i, row in enumerate(rows[:6]):
        prefix = "  HDR" if i == 0 else f"  R{i:>2}"
        print(f"    {prefix}: {row}")


def find_section_by_heading(soup: BeautifulSoup, heading_text: str) -> Optional[Tag]:
    """Find a <section> whose heading contains the given text."""
    for section in soup.find_all("section"):
        h2 = section.find(["h1", "h2", "h3"])
        if h2 and heading_text.lower() in h2.get_text(strip=True).lower():
            return section
    return None


def find_section_by_id(soup: BeautifulSoup, section_id: str) -> Optional[Tag]:
    """Find a <section> by its id attribute."""
    return soup.find("section", id=section_id)


# ---------------------------------------------------------------------------
# TEST 1 -- Fetch Company Page
# ---------------------------------------------------------------------------
def test_fetch_company_page(client: httpx.Client) -> tuple[Optional[BeautifulSoup], str]:
    print_header("TEST 1: Fetch Company Page")

    # Try consolidated first
    for label, url in [("CONSOLIDATED", CONSOLIDATED_URL), ("STANDALONE", STANDALONE_URL)]:
        print_sub(f"Trying {label}: {url}")
        resp = client.get(url, follow_redirects=True)
        print(f"  HTTP Status : {resp.status_code}")
        print(f"  Final URL   : {resp.url}")
        print(f"  Content-Type: {resp.headers.get('content-type', 'N/A')}")
        print(f"  Body length : {len(resp.text):,} chars")

        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "html.parser")
            title = soup.title.string.strip() if soup.title else "N/A"
            print(f"  Page title  : {title}")

            # Check if we got a login page instead
            login_form = soup.find("form", {"action": "/login/"})
            if login_form:
                print("  WARNING: Redirected to login page -- authentication required.")
                continue

            # Check for company name element
            company_name_el = soup.find("h1")
            if company_name_el:
                print(f"  Company (h1): {company_name_el.get_text(strip=True)}")

            # Enumerate top-level sections
            sections = soup.find_all("section")
            section_ids = [s.get("id", "(no-id)") for s in sections]
            print(f"  Sections ({len(sections)}): {section_ids}")

            return soup, str(resp.url)

        if resp.status_code in (401, 403):
            print("  AUTH REQUIRED: This endpoint needs login.")
        elif resp.status_code == 404:
            print("  NOT FOUND: This URL does not exist for the company.")

    print("\n  RESULT: Could not fetch any page successfully.")
    return None, ""


# ---------------------------------------------------------------------------
# TEST 2 -- Financial Data Extraction
# ---------------------------------------------------------------------------
FINANCIAL_SECTIONS = [
    ("quarters", "Quarterly Results", "quarterly-shp"),
    ("profit-loss", "Profit & Loss", "profit-loss"),
    ("balance-sheet", "Balance Sheet", "balance-sheet"),
    ("cash-flow", "Cash Flow", "cash-flow"),
    ("ratios", "Ratios", "ratios"),
    ("shareholding", "Shareholding Pattern", "shareholding"),
]


def test_financial_data(soup: BeautifulSoup) -> None:
    print_header("TEST 2: Financial Data Extraction")

    for section_key, label, section_id in FINANCIAL_SECTIONS:
        print_sub(label)

        # Try finding by id first, then by heading text
        section = find_section_by_id(soup, section_id)
        if not section:
            section = find_section_by_heading(soup, label)

        if not section:
            # Try partial id match
            for s in soup.find_all("section"):
                sid = s.get("id", "")
                if section_key in sid.lower():
                    section = s
                    break

        if not section:
            print(f"  Section '{label}' (id={section_id}) NOT FOUND on page.")
            continue

        actual_id = section.get("id", "(no id)")
        print(f"  Found section id='{actual_id}'")

        rows = extract_table(section, max_rows=5)
        print_table(rows, label)

        # Check for "view more" / "button-plain" links that load more data
        buttons = section.find_all("button") or section.find_all("a", class_="button-plain")
        if buttons:
            btn_texts = [b.get_text(strip=True) for b in buttons[:5]]
            print(f"  Buttons/links found: {btn_texts}")


# ---------------------------------------------------------------------------
# TEST 3 -- Concall / Transcript Links
# ---------------------------------------------------------------------------
def test_concall_transcripts(soup: BeautifulSoup, page_url: str) -> None:
    print_header("TEST 3: Concall / Transcript Data")

    # Strategy 1 -- look for dedicated section
    for keyword in ["concall", "transcript", "earnings call", "investor call", "documents"]:
        section = find_section_by_heading(soup, keyword)
        if section:
            print(f"  Found section matching '{keyword}'")
            links = section.find_all("a", href=True)
            for link in links[:10]:
                print(f"    -> {link.get_text(strip=True)}: {link['href']}")

    # Strategy 2 -- scan all links on the page
    concall_links = []
    for a in soup.find_all("a", href=True):
        href = a["href"].lower()
        text = a.get_text(strip=True).lower()
        combined = href + " " + text
        if any(kw in combined for kw in ["concall", "transcript", "earnings", "investor call", "annual report"]):
            concall_links.append({
                "text": a.get_text(strip=True),
                "href": a["href"],
            })

    if concall_links:
        print(f"\n  Found {len(concall_links)} concall/transcript/report links:")
        for item in concall_links[:15]:
            print(f"    -> [{item['text']}] {item['href']}")
    else:
        print("  No concall/transcript links found on the page.")

    # Strategy 3 -- check for embedded JSON data (Screener sometimes embeds data in script tags)
    for script in soup.find_all("script"):
        script_text = script.string or ""
        if "concall" in script_text.lower() or "transcript" in script_text.lower():
            print("\n  Found script block mentioning concall/transcript.")
            # Show a snippet
            idx = script_text.lower().find("concall")
            if idx == -1:
                idx = script_text.lower().find("transcript")
            snippet = script_text[max(0, idx - 100):idx + 200]
            print(f"    Snippet: ...{snippet}...")
            break

    # Strategy 4 -- look for a "Documents" section
    doc_section = find_section_by_heading(soup, "document")
    if doc_section:
        print("\n  Found 'Documents' section:")
        links = doc_section.find_all("a", href=True)
        for link in links[:10]:
            print(f"    -> {link.get_text(strip=True)}: {link['href']}")


# ---------------------------------------------------------------------------
# TEST 4 -- Peer Comparison
# ---------------------------------------------------------------------------
def test_peer_comparison(soup: BeautifulSoup) -> None:
    print_header("TEST 4: Peer Comparison Data")

    # Look for peer section
    peer_section = find_section_by_id(soup, "peers")
    if not peer_section:
        peer_section = find_section_by_heading(soup, "peer")

    if peer_section:
        print("  Peer comparison section FOUND.")

        # Check if the table is loaded dynamically via JS
        placeholder = peer_section.find(id="peers-table-placeholder")
        if placeholder:
            print(f"  NOTE: Peer table is JS-loaded (placeholder: '{placeholder.get_text(strip=True)}')")
            print("  The actual peer data is fetched client-side via JavaScript.")
            print("  Static HTML scraping will NOT get the peer table data.")
            print("  Options to get peer data:")
            print("    1. Use a headless browser (Playwright/Selenium)")
            print("    2. Reverse-engineer the XHR API call the page makes")
            print("    3. Use Screener's market/industry pages instead")

        rows = extract_table(peer_section, max_rows=10)
        if rows:
            print_table(rows, "Peers")
        else:
            print("  [Peers] No static table -- confirmed JS-only loading.")

        # Check for sector/industry classification info
        sub_p = peer_section.find("p", class_="sub")
        if sub_p:
            print(f"\n  Sector classification: {sub_p.get_text(strip=True)}")

        # Check for benchmark indices
        benchmarks = peer_section.find(id="benchmarks")
        if benchmarks:
            bench_links = benchmarks.find_all("a")
            print(f"  Benchmark indices: {[a.get_text(strip=True) for a in bench_links]}")

        # Check for peer links
        peer_links = peer_section.find_all("a", href=True)
        if peer_links:
            print(f"\n  Links in peers section ({len(peer_links)}):")
            for link in peer_links[:10]:
                print(f"    -> {link.get_text(strip=True)}: {link['href']}")
    else:
        print("  Peer comparison section NOT FOUND on this page.")
        for a in soup.find_all("a", href=True):
            if "peer" in a.get_text(strip=True).lower() or "peer" in a["href"].lower():
                print(f"  Found peer-related link: {a.get_text(strip=True)} -> {a['href']}")


# ---------------------------------------------------------------------------
# TEST 5 -- Export / Excel Endpoint
# ---------------------------------------------------------------------------
def test_export(client: httpx.Client, soup: Optional[BeautifulSoup] = None) -> None:
    print_header("TEST 5: Export / Excel Endpoint")

    # Step 1 -- Discover the real export URL from the page HTML
    real_export_url = None
    if soup:
        export_btn = soup.find("button", attrs={"formaction": True})
        if export_btn and "export" in export_btn.get("formaction", ""):
            real_export_url = BASE_URL + export_btn["formaction"]
            print(f"  Discovered export URL from page: {real_export_url}")
            aria = export_btn.get("aria-label", "")
            classes = export_btn.get("class", [])
            print(f"  Button label: '{aria}'  |  Classes: {classes}")
        else:
            # Scan all elements with formaction
            for el in soup.find_all(attrs={"formaction": True}):
                fa = el["formaction"]
                if "export" in fa:
                    real_export_url = BASE_URL + fa
                    print(f"  Discovered export URL from element: {real_export_url}")
                    break

    # Collect all URLs to try
    urls_to_try = []
    if real_export_url:
        urls_to_try.append(("DISCOVERED (from page)", real_export_url))
    for guess in EXPORT_URL_GUESSES:
        urls_to_try.append(("GUESSED", guess))

    for label, url in urls_to_try:
        print_sub(f"{label}: {url}")
        try:
            resp = client.get(url, follow_redirects=True)
            print(f"  HTTP Status : {resp.status_code}")
            print(f"  Final URL   : {resp.url}")
            ct = resp.headers.get("content-type", "N/A")
            print(f"  Content-Type: {ct}")
            cd = resp.headers.get("content-disposition", "N/A")
            print(f"  Content-Disp: {cd}")
            print(f"  Body length : {len(resp.content):,} bytes")

            final_url_str = str(resp.url)
            if resp.status_code == 200:
                if "spreadsheet" in ct or "excel" in ct or "octet-stream" in ct:
                    print("  RESULT: Got an Excel/binary file download!")
                elif "html" in ct:
                    mini_soup = BeautifulSoup(resp.text, "html.parser")
                    title = mini_soup.title.string.strip() if mini_soup.title else ""
                    if "login" in title.lower() or "register" in title.lower():
                        print(f"  AUTH REQUIRED: Redirected to '{title}' page.")
                        print(f"  CONCLUSION: Excel export requires a Screener.in account (free registration).")
                    elif mini_soup.find("form", {"action": "/login/"}):
                        print("  AUTH REQUIRED: Login form detected.")
                    else:
                        print(f"  Got HTML page (title: {title}). Possibly needs auth.")
                elif "json" in ct:
                    data = resp.json()
                    print(f"  Got JSON response. Keys: {list(data.keys()) if isinstance(data, dict) else type(data)}")
                    sample = json.dumps(data, indent=2)[:500]
                    print(f"  Sample:\n{sample}")
                else:
                    print(f"  Got response with content-type: {ct}")
                    print(f"  First 200 bytes: {resp.content[:200]}")
            elif resp.status_code in (401, 403):
                print("  AUTH REQUIRED.")
            elif resp.status_code == 404:
                print("  NOT FOUND.")
        except httpx.HTTPError as e:
            print(f"  HTTP ERROR: {e}")

        time.sleep(0.5)  # Be respectful


# ---------------------------------------------------------------------------
# BONUS -- Extract Top-Level Company Metadata
# ---------------------------------------------------------------------------
def extract_company_metadata(soup: BeautifulSoup) -> None:
    print_header("BONUS: Company Metadata / Key Metrics")

    # Look for the top ratios list (Market Cap, Current Price, etc.)
    top_ratios = soup.find("div", id="top-ratios")
    if not top_ratios:
        top_ratios = soup.find("ul", id="top-ratios")
    if not top_ratios:
        # Try finding by class
        for div in soup.find_all("div"):
            if "top-ratios" in (div.get("id", "") + " ".join(div.get("class", []))):
                top_ratios = div
                break

    if top_ratios:
        print("  Top-level ratios found:")
        items = top_ratios.find_all("li")
        for item in items:
            name_el = item.find("span", class_="name")
            value_el = item.find("span", class_="number") or item.find("span", class_="value")
            if name_el:
                name = name_el.get_text(strip=True)
                value = value_el.get_text(strip=True) if value_el else item.get_text(strip=True)
                print(f"    {name}: {value}")
    else:
        # Fallback: look for any key-value list at the top
        print("  'top-ratios' element not found. Scanning for key metrics...")
        # Try the warehouse data
        for script in soup.find_all("script"):
            script_text = script.string or ""
            if "var defined" in script_text or "warehouse" in script_text.lower():
                print("  Found warehouse/defined data in script tag.")
                # Extract a snippet
                for line in script_text.split("\n"):
                    line = line.strip()
                    if line and len(line) < 200 and ("=" in line or ":" in line):
                        print(f"    {line}")

    # Look for the company description / about section
    about = soup.find("div", class_="about")
    if not about:
        about = soup.find("div", class_="company-profile")
    if not about:
        about = find_section_by_heading(soup, "about")

    if about:
        text = about.get_text(strip=True)[:300]
        print(f"\n  About: {text}...")

    # Look for pros / cons
    for label in ["pros", "cons"]:
        el = soup.find("div", class_=label) or soup.find("div", id=label)
        if el:
            items = el.find_all("li")
            print(f"\n  {label.upper()} ({len(items)}):")
            for li in items[:5]:
                print(f"    - {li.get_text(strip=True)}")


# ---------------------------------------------------------------------------
# EXTRA -- Scan for all data-bearing script tags and API patterns
# ---------------------------------------------------------------------------
def scan_embedded_data(soup: BeautifulSoup) -> None:
    print_header("EXTRA: Embedded JSON / Script Data Scan")

    found_any = False
    for i, script in enumerate(soup.find_all("script")):
        src = script.get("src", "")
        text = script.string or ""

        # Skip external scripts and empty ones
        if src or len(text) < 50:
            continue

        # Look for interesting patterns
        patterns = {
            "Chart data": ["new Highcharts", "Highcharts.chart", "chart_data", "chartData"],
            "Warehouse data": ["warehouse", "warehouseData"],
            "JSON data": ["JSON.parse", "var data"],
            "API endpoints": ["/api/", "fetch(", "$.ajax", "XMLHttpRequest"],
            "Financial data": ["quarterly", "annual", "profit", "revenue", "balance"],
        }

        matched = []
        for category, keywords in patterns.items():
            if any(kw.lower() in text.lower() for kw in keywords):
                matched.append(category)

        if matched:
            found_any = True
            print(f"\n  Script block #{i} matches: {matched}")
            # Show first 300 chars
            snippet = text.strip()[:300]
            print(f"    Snippet: {snippet}...")

    if not found_any:
        print("  No significant embedded data found in script tags.")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    print("\n" + "=" * 80)
    print("  SCREENER.IN SCRAPING TEST -- VIMTA LABS")
    print("  " + "=" * 76)
    print(f"  Date       : 2026-02-22")
    print(f"  Target     : {COMPANY_SLUG}")
    print(f"  Consolidated: {CONSOLIDATED_URL}")
    print(f"  Standalone  : {STANDALONE_URL}")
    print("=" * 80)

    with httpx.Client(headers=HEADERS, timeout=30.0) as client:
        # Test 1
        soup, page_url = test_fetch_company_page(client)

        if soup is None:
            print("\n\nFATAL: Could not fetch any company page. Remaining tests skipped.")
            sys.exit(1)

        # Test 2
        test_financial_data(soup)

        # Test 3
        test_concall_transcripts(soup, page_url)

        # Test 4
        test_peer_comparison(soup)

        # Bonus
        extract_company_metadata(soup)

        # Extra
        scan_embedded_data(soup)

        # Test 5 (last -- may be rate-limited)
        time.sleep(1)
        test_export(client, soup=soup)

    print("\n" + "=" * 80)
    print("  ALL TESTS COMPLETE")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
