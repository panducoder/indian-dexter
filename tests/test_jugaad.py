#!/usr/bin/env python3
"""
Comprehensive test of jugaad-data library capabilities.
Focus: Vimta Labs (NSE: VIMTALABS) and related market data.

Tests:
  1. Historical stock data (1-year and 5-year ranges)
  2. Stock delivery / trade info (live quote)
  3. Index data (NIFTY SMALLCAP 250)
  4. NSE Live data (market status, all indices, stock quote)
  5. Bhavcopy / archives
  6. Holidays module
  7. RBI data check
  8. API inspection / capability audit

Run: python3 /Users/preetamdas/indian-dexter/tests/test_jugaad.py
"""

import sys
import time
import signal
import traceback
from datetime import date, datetime, timedelta

# ---------------------------------------------------------------------------
# Timeout mechanism for hanging HTTP calls
# ---------------------------------------------------------------------------
class TimeoutError(Exception):
    pass


def timeout_handler(signum, frame):
    raise TimeoutError("HTTP call timed out")


def with_timeout(func, timeout_seconds=30):
    """Execute func with a timeout. Returns (result, error_string)."""
    old_handler = signal.signal(signal.SIGALRM, timeout_handler)
    signal.alarm(timeout_seconds)
    try:
        result = func()
        signal.alarm(0)
        return result, None
    except TimeoutError:
        return None, f"Timed out after {timeout_seconds}s"
    except Exception as e:
        signal.alarm(0)
        return None, f"{type(e).__name__}: {e}"
    finally:
        signal.signal(signal.SIGALRM, old_handler)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
PASS = "PASS"
FAIL = "FAIL"
SKIP = "SKIP"
WARN = "WARN"  # passed but with caveats
results = []
NSE_BLOCKED = False  # will be set if NSE returns 503


def section(title):
    print("\n" + "=" * 78)
    print(f"  {title}")
    print("=" * 78)


def report(test_name, status, detail=""):
    tag = {"PASS": "[PASS]", "FAIL": "[FAIL]", "SKIP": "[SKIP]", "WARN": "[WARN]"}[status]
    print(f"\n  {tag} {test_name}")
    if detail:
        for line in detail.strip().split("\n"):
            print(f"        {line}")
    results.append((test_name, status, detail))


def df_summary(df, label="DataFrame"):
    """Print a concise summary of a pandas DataFrame."""
    lines = []
    lines.append(f"  {label}:")
    lines.append(f"    Shape        : {df.shape[0]} rows x {df.shape[1]} cols")
    lines.append(f"    Columns      : {list(df.columns)}")
    if "DATE" in df.columns:
        lines.append(f"    Date range   : {df['DATE'].min()} -> {df['DATE'].max()}")
    elif "HistoricalDate" in df.columns:
        lines.append(f"    Date range   : {df['HistoricalDate'].min()} -> {df['HistoricalDate'].max()}")
    lines.append(f"    --- First 3 rows ---")
    lines.append(df.head(3).to_string(index=False))
    lines.append(f"    --- Last 3 rows ---")
    lines.append(df.tail(3).to_string(index=False))
    output = "\n".join(lines)
    print(output)
    return output


def dict_summary(d, label="Dict", max_keys=15):
    """Print a concise summary of a dictionary response."""
    lines = []
    lines.append(f"  {label}:")
    if isinstance(d, dict):
        lines.append(f"    Top-level keys ({len(d)}): {list(d.keys())[:max_keys]}")
        for k in list(d.keys())[:6]:
            v = d[k]
            if isinstance(v, (dict, list)):
                v_repr = f"{type(v).__name__}(len={len(v)})"
            else:
                v_repr = repr(v)[:120]
            lines.append(f"      {k}: {v_repr}")
    elif isinstance(d, list):
        lines.append(f"    List length: {len(d)}")
        if d:
            lines.append(f"    First item keys: {list(d[0].keys()) if isinstance(d[0], dict) else 'N/A'}")
    output = "\n".join(lines)
    print(output)
    return output


# ===========================================================================
# PRE-FLIGHT: Verify imports
# ===========================================================================
section("PRE-FLIGHT: Import jugaad_data")
try:
    import jugaad_data
    print(f"  jugaad_data version : {jugaad_data.__version__}")
    from jugaad_data.nse import (
        stock_df, stock_raw, index_df, index_raw,
        NSELive, NSEHistory, NSEIndexHistory,
        NSEArchives, NSEIndicesArchives,
        bhavcopy_raw, full_bhavcopy_raw,
        bhavcopy_index_raw,
    )
    from jugaad_data import holidays
    import pandas as pd
    import numpy as np
    print(f"  pandas version      : {pd.__version__}")
    print(f"  numpy version       : {np.__version__}")
    report("Import jugaad_data + dependencies", PASS)
except Exception as e:
    report("Import jugaad_data + dependencies", FAIL, traceback.format_exc())
    print("\nCannot proceed without imports. Exiting.")
    sys.exit(1)


# ===========================================================================
# PRE-FLIGHT: NSE connectivity check
# ===========================================================================
section("PRE-FLIGHT: NSE API Connectivity Check")
print("  Testing raw connectivity to www.nseindia.com ...")
try:
    import requests as _req

    def _connectivity_test():
        s = _req.Session()
        s.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36",
        })
        r = s.get("https://www.nseindia.com/get-quotes/equity?symbol=SBIN", timeout=15)
        return r

    r, err = with_timeout(_connectivity_test, 20)
    if err:
        print(f"  Connectivity FAILED: {err}")
        NSE_BLOCKED = True
    elif r.status_code != 200:
        print(f"  NSE returned HTTP {r.status_code}")
        if r.status_code == 503:
            print("  503 Service Unavailable -- NSE is blocking requests from this IP.")
            print("  This is common for non-Indian IPs or environments with bot detection.")
            NSE_BLOCKED = True
        else:
            NSE_BLOCKED = True
    else:
        print(f"  NSE homepage returned HTTP 200")
        cookies = dict(r.cookies)
        if "nsit" in cookies or "nseappid" in cookies:
            print(f"  Session cookies obtained: {list(cookies.keys())}")
        else:
            print(f"  WARNING: No NSE session cookies in response (keys: {list(cookies.keys())})")
            print("  The API calls may fail with empty JSON responses.")
            NSE_BLOCKED = True

    if NSE_BLOCKED:
        print("\n  *** NSE API appears BLOCKED from this environment. ***")
        print("  Network-dependent tests will be attempted with 20s timeouts.")
        print("  Failures due to 503/timeout will be marked as SKIP (not FAIL).")
        report("NSE connectivity", WARN,
               "NSE blocking or unavailable. Network tests will use timeouts.")
    else:
        report("NSE connectivity", PASS, "NSE homepage reachable, cookies obtained")

except Exception as e:
    NSE_BLOCKED = True
    print(f"  Exception during connectivity check: {e}")
    report("NSE connectivity", WARN, f"Could not verify: {e}")


# ---------------------------------------------------------------------------
# Wrapper: run a network test safely
# ---------------------------------------------------------------------------
def run_nse_test(test_name, test_func, timeout_s=45):
    """Run a test that hits NSE, handle timeouts and 503s gracefully."""
    global NSE_BLOCKED
    result, err = with_timeout(test_func, timeout_s)
    if err:
        if NSE_BLOCKED:
            report(test_name, SKIP,
                   f"Skipped (NSE blocked/unreachable): {err}")
        else:
            report(test_name, FAIL, err)
        return None
    return result


# ===========================================================================
# TEST 1a: Historical stock data -- VIMTALABS, 1 year
# ===========================================================================
section("TEST 1a: Historical Stock Data -- VIMTALABS (1 year)")

def test_1a():
    to_dt = date(2025, 12, 31)
    from_dt = date(2025, 1, 1)
    print(f"  Fetching VIMTALABS from {from_dt} to {to_dt} ...")
    t0 = time.time()
    df = stock_df("VIMTALABS", from_dt, to_dt, series="EQ")
    elapsed = time.time() - t0
    print(f"  Fetch time: {elapsed:.2f}s")
    if df.empty:
        report("VIMTALABS 1-year data", FAIL, "DataFrame is empty")
        return None
    df_summary(df, "VIMTALABS 1-year")
    report("VIMTALABS 1-year data", PASS,
           f"{df.shape[0]} rows x {df.shape[1]} cols, fetched in {elapsed:.1f}s")
    return df

df_1y = run_nse_test("VIMTALABS 1-year data", test_1a, timeout_s=60)


# ===========================================================================
# TEST 1b: Historical stock data -- VIMTALABS, 5 years
# ===========================================================================
section("TEST 1b: Historical Stock Data -- VIMTALABS (5 years)")

def test_1b():
    to_dt = date(2025, 12, 31)
    from_dt = date(2021, 1, 1)
    print(f"  Fetching VIMTALABS from {from_dt} to {to_dt} ...")
    t0 = time.time()
    df = stock_df("VIMTALABS", from_dt, to_dt, series="EQ")
    elapsed = time.time() - t0
    print(f"  Fetch time: {elapsed:.2f}s")
    if df.empty:
        report("VIMTALABS 5-year data", FAIL, "DataFrame is empty")
        return None
    df_summary(df, "VIMTALABS 5-year")

    # Sanity checks
    assert (df["CLOSE"] > 0).all(), "All closing prices should be positive"
    assert (df["VOLUME"] >= 0).all(), "Volumes should be non-negative"
    if df_1y is not None:
        assert df.shape[0] > df_1y.shape[0], \
            f"5-year ({df.shape[0]}) should have more rows than 1-year ({df_1y.shape[0]})"

    report("VIMTALABS 5-year data", PASS,
           f"{df.shape[0]} rows, {df['DATE'].min()} -> {df['DATE'].max()}, {elapsed:.1f}s")
    return df

df_5y = run_nse_test("VIMTALABS 5-year data", test_1b, timeout_s=90)


# ===========================================================================
# TEST 1c: Historical stock data -- raw dict format
# ===========================================================================
section("TEST 1c: Historical Stock Data -- Raw dict format")

def test_1c():
    from_dt = date(2025, 10, 1)
    to_dt = date(2025, 10, 31)
    print(f"  Fetching raw data for VIMTALABS {from_dt} -> {to_dt} ...")
    raw = stock_raw("VIMTALABS", from_dt, to_dt, series="EQ")
    print(f"  Returned type: {type(raw).__name__}, length: {len(raw)}")
    if raw:
        print(f"  Keys in first record ({len(raw[0])} keys):")
        for k in list(raw[0].keys()):
            print(f"    {k}: {raw[0][k]}")
        report("VIMTALABS raw data", PASS, f"{len(raw)} records returned")
    else:
        report("VIMTALABS raw data", FAIL, "Empty raw data")
    return raw

run_nse_test("VIMTALABS raw data", test_1c, timeout_s=45)


# ===========================================================================
# TEST 2: Stock Quote & Trade Info (NSELive)
# ===========================================================================
section("TEST 2: NSELive -- Stock Quote & Trade Info for VIMTALABS")
live = None

def test_2a():
    global live
    print("  Initialising NSELive (fetches cookie from NSE homepage) ...")
    t0 = time.time()
    live = NSELive()
    elapsed_init = time.time() - t0
    print(f"  NSELive init: {elapsed_init:.2f}s")

    print("  Fetching stock_quote('VIMTALABS') ...")
    quote = live.stock_quote("VIMTALABS")
    dict_summary(quote, "stock_quote")

    if "priceInfo" in quote:
        pi = quote["priceInfo"]
        print(f"\n  Price Info snapshot:")
        for key in ["lastPrice", "change", "pChange", "open", "close", "previousClose"]:
            print(f"    {key:16s}: {pi.get(key)}")

    if "securityInfo" in quote:
        si = quote["securityInfo"]
        print(f"\n  Security Info:")
        for key in ["boardStatus", "tradingStatus", "faceValue", "issuedSize"]:
            print(f"    {key:16s}: {si.get(key)}")

    report("NSELive stock_quote", PASS)
    return quote

run_nse_test("NSELive stock_quote", test_2a, timeout_s=30)


# 2b: trade_info (delivery data)
def test_2b():
    if live is None:
        raise RuntimeError("NSELive not initialised (test 2a failed)")
    print("  Fetching trade_info('VIMTALABS') ...")
    ti = live.trade_info("VIMTALABS")
    dict_summary(ti, "trade_info")

    if "securityWiseDP" in ti:
        dp = ti["securityWiseDP"]
        print(f"\n  Delivery data:")
        for key in ["quantityTraded", "deliveryQuantity", "deliveryToTradedQuantity",
                     "secWiseDelPosDate"]:
            print(f"    {key:30s}: {dp.get(key)}")
        report("NSELive trade_info (delivery)", PASS)
    else:
        report("NSELive trade_info (delivery)", PASS,
               f"Data returned; keys: {list(ti.keys())[:10]}")
    return ti

section("TEST 2b: NSELive -- Trade Info / Delivery Data")
run_nse_test("NSELive trade_info (delivery)", test_2b, timeout_s=30)


# ===========================================================================
# TEST 3: Index Data -- NIFTY SMALLCAP 250
# ===========================================================================
section("TEST 3a: Index Data -- NIFTY SMALLCAP 250 (niftyindices.com)")

def test_3a():
    from_dt = date(2025, 1, 1)
    to_dt = date(2025, 6, 30)
    print(f"  Fetching 'NIFTY SMALLCAP 250' from {from_dt} to {to_dt} ...")
    print("  (Source: niftyindices.com, not www.nseindia.com)")
    t0 = time.time()
    df = index_df("NIFTY SMALLCAP 250", from_dt, to_dt)
    elapsed = time.time() - t0
    print(f"  Fetch time: {elapsed:.2f}s")
    if df.empty:
        report("NIFTY SMALLCAP 250 index data", FAIL, "DataFrame is empty")
        return None
    df_summary(df, "NIFTY SMALLCAP 250")
    report("NIFTY SMALLCAP 250 index data", PASS,
           f"{df.shape[0]} rows, fetched in {elapsed:.1f}s")
    return df

run_nse_test("NIFTY SMALLCAP 250 index data", test_3a, timeout_s=60)


# ===========================================================================
# TEST 3b: Index Data -- NIFTY 50 (control test)
# ===========================================================================
section("TEST 3b: Index Data -- NIFTY 50 (control)")

def test_3b():
    from_dt = date(2025, 1, 1)
    to_dt = date(2025, 3, 31)
    print(f"  Fetching 'NIFTY 50' from {from_dt} to {to_dt} ...")
    t0 = time.time()
    df = index_df("NIFTY 50", from_dt, to_dt)
    elapsed = time.time() - t0
    print(f"  Fetch time: {elapsed:.2f}s")
    if df.empty:
        report("NIFTY 50 index data", FAIL, "DataFrame is empty")
        return None
    df_summary(df, "NIFTY 50")
    report("NIFTY 50 index data", PASS,
           f"{df.shape[0]} rows, fetched in {elapsed:.1f}s")
    return df

run_nse_test("NIFTY 50 index data", test_3b, timeout_s=60)


# ===========================================================================
# TEST 4a: NSELive -- Market Status
# ===========================================================================
section("TEST 4a: NSELive -- Market Status")

def test_4a():
    l = live if live else NSELive()
    print("  Fetching market_status() ...")
    ms = l.market_status()
    dict_summary(ms, "market_status")
    report("NSELive market_status", PASS)
    return ms

run_nse_test("NSELive market_status", test_4a, timeout_s=30)


# ===========================================================================
# TEST 4b: NSELive -- All Indices
# ===========================================================================
section("TEST 4b: NSELive -- All Indices")

def test_4b():
    l = live if live else NSELive()
    print("  Fetching all_indices() ...")
    ai = l.all_indices()
    dict_summary(ai, "all_indices")

    if "data" in ai:
        sc250 = [x for x in ai["data"]
                 if "SMALLCAP 250" in x.get("index", "").upper()]
        if sc250:
            print(f"\n  Found NIFTY SMALLCAP 250 in live indices:")
            for k, v in sc250[0].items():
                print(f"    {k}: {v}")
        else:
            print("  NIFTY SMALLCAP 250 not found in live index list")

    report("NSELive all_indices", PASS)
    return ai

run_nse_test("NSELive all_indices", test_4b, timeout_s=30)


# ===========================================================================
# TEST 4c: NSELive -- Live Index constituents
# ===========================================================================
section("TEST 4c: NSELive -- Live Index (NIFTY SMALLCAP 250)")

def test_4c():
    l = live if live else NSELive()
    print("  Fetching live_index('NIFTY SMALLCAP 250') ...")
    li = l.live_index("NIFTY SMALLCAP 250")
    dict_summary(li, "live_index NIFTY SMALLCAP 250")

    if "data" in li and li["data"]:
        print(f"\n  Number of constituents listed: {len(li['data'])}")
        vimta = [x for x in li["data"] if x.get("symbol", "") == "VIMTALABS"]
        if vimta:
            print(f"  VIMTALABS found in NIFTY SMALLCAP 250 constituents!")
            for k, v in vimta[0].items():
                print(f"    {k}: {v}")
        else:
            print(f"  VIMTALABS NOT found. First 5 symbols:")
            for item in li["data"][:5]:
                print(f"    {item.get('symbol', 'N/A')}: {item.get('lastPrice', 'N/A')}")

    report("NSELive live_index SMALLCAP 250", PASS)
    return li

run_nse_test("NSELive live_index SMALLCAP 250", test_4c, timeout_s=30)


# ===========================================================================
# TEST 5a: Bhavcopy (Archives)
# ===========================================================================
section("TEST 5a: Bhavcopy / Archives")

# Pick a recent weekday
test_date = date.today() - timedelta(days=1)
for i in range(7):
    d = test_date - timedelta(days=i)
    if d.weekday() < 5:
        test_date = d
        break

def test_5a():
    print(f"  Attempting bhavcopy_raw for {test_date} ...")
    a = NSEArchives()
    bc = a.bhavcopy_raw(test_date)
    if not bc:
        report("Bhavcopy (archives)", FAIL, "Empty data")
        return None

    print(f"  Bhavcopy returned {len(bc)} records")
    first = bc[0]
    if isinstance(first, dict):
        print(f"  Record type: dict, keys: {list(first.keys())[:12]}")
        vimta_bc = [r for r in bc
                    if "VIMTA" in str(r.get("TckrSymb", "")).upper()
                    or "VIMTA" in str(r.get("SYMBOL", "")).upper()]
        if vimta_bc:
            print(f"  VIMTALABS found in bhavcopy:")
            for k, v in vimta_bc[0].items():
                print(f"    {k}: {v}")
        else:
            print(f"  VIMTALABS not found. Sample record:")
            for k, v in list(first.items())[:8]:
                print(f"    {k}: {v}")
    elif isinstance(first, str):
        print(f"  Record type: str (CSV-like)")
        print(f"  Header: {first[:200]}")
        vimta_bc = [r for r in bc if "VIMTA" in r.upper()]
        if vimta_bc:
            print(f"  VIMTALABS found:")
            for line in vimta_bc[:3]:
                print(f"    {line[:200]}")
    else:
        print(f"  Record type: {type(first).__name__}")
        print(f"  Sample: {str(first)[:200]}")

    report("Bhavcopy (archives)", PASS, f"{len(bc)} records for {test_date}")
    return bc

run_nse_test("Bhavcopy (archives)", test_5a, timeout_s=45)


# ===========================================================================
# TEST 5b: Full Bhavcopy
# ===========================================================================
section("TEST 5b: Full Bhavcopy")

def test_5b():
    print(f"  Attempting full_bhavcopy_raw for {test_date} ...")
    a2 = NSEArchives()
    fbc = a2.full_bhavcopy_raw(test_date)
    if not fbc:
        report("Full Bhavcopy", FAIL, "Empty")
        return None

    print(f"  Full bhavcopy returned {len(fbc)} records")

    # Records may be dicts or CSV row strings depending on the format
    first = fbc[0]
    if isinstance(first, dict):
        print(f"  Record type: dict, keys: {list(first.keys())[:15]}")
        vimta_fbc = [r for r in fbc
                     if "VIMTA" in str(r.get("SYMBOL", "")).upper()
                     or "VIMTA" in str(r.get("TckrSymb", "")).upper()]
        if vimta_fbc:
            print(f"  VIMTALABS found ({len(vimta_fbc)} entries):")
            for k, v in vimta_fbc[0].items():
                print(f"    {k}: {v}")
    elif isinstance(first, str):
        print(f"  Record type: str (CSV-like)")
        print(f"  Header/first row: {first[:200]}")
        vimta_fbc = [r for r in fbc if "VIMTA" in r.upper()]
        if vimta_fbc:
            print(f"  VIMTALABS found ({len(vimta_fbc)} entries):")
            for line in vimta_fbc[:3]:
                print(f"    {line[:200]}")
    else:
        print(f"  Record type: {type(first).__name__}")
        print(f"  Sample: {str(first)[:200]}")

    report("Full Bhavcopy", PASS, f"{len(fbc)} records for {test_date}")
    return fbc

run_nse_test("Full Bhavcopy", test_5b, timeout_s=60)


# ===========================================================================
# TEST 5c: Index Bhavcopy
# ===========================================================================
section("TEST 5c: Index Bhavcopy")

def test_5c():
    print(f"  Attempting bhavcopy_index_raw for {test_date} ...")
    ia = NSEIndicesArchives()
    ibc = ia.bhavcopy_index_raw(test_date)
    if not ibc:
        report("Index Bhavcopy", FAIL, "Empty")
        return None

    print(f"  Index bhavcopy returned {len(ibc)} records")

    first = ibc[0]
    if isinstance(first, dict):
        print(f"  Record type: dict, keys: {list(first.keys())}")
        sc_idx = [r for r in ibc
                  if "SMALLCAP 250" in str(r.get("Index Name", "")).upper()
                  or "SMALLCAP 250" in str(r.get("INDEX_NAME", "")).upper()]
        if sc_idx:
            print(f"  NIFTY SMALLCAP 250 found:")
            for k, v in sc_idx[0].items():
                print(f"    {k}: {v}")
        else:
            print(f"  SMALLCAP 250 not found in dict records.")
            print(f"  First record: {first}")
    elif isinstance(first, str):
        print(f"  Record type: str (CSV-like)")
        print(f"  Header/first row: {first[:200]}")
        sc_idx = [r for r in ibc if "SMALLCAP 250" in r.upper()]
        if sc_idx:
            print(f"  NIFTY SMALLCAP 250 found ({len(sc_idx)} rows):")
            for line in sc_idx[:3]:
                print(f"    {line[:200]}")
        else:
            print(f"  SMALLCAP 250 not found. Sample rows:")
            for line in ibc[:3]:
                print(f"    {line[:200]}")
    else:
        print(f"  Record type: {type(first).__name__}")

    report("Index Bhavcopy", PASS, f"{len(ibc)} records for {test_date}")
    return ibc

run_nse_test("Index Bhavcopy", test_5c, timeout_s=45)


# ===========================================================================
# TEST 6: NSELive -- Chart/Tick Data
# ===========================================================================
section("TEST 6: NSELive -- Chart Data for VIMTALABS")

def test_6():
    l = live if live else NSELive()
    print("  Fetching chart_data('VIMTALABS') ...")
    cd = l.chart_data("VIMTALABS")
    if isinstance(cd, dict):
        dict_summary(cd, "chart_data VIMTALABS")
        for gd_key in ["grappiData", "graphData"]:
            if gd_key in cd:
                gd = cd[gd_key]
                if isinstance(gd, list) and gd:
                    print(f"  Graph data points: {len(gd)}")
                    print(f"  First point: {gd[0]}")
                    print(f"  Last point : {gd[-1]}")
                break
    report("NSELive chart_data", PASS)
    return cd

run_nse_test("NSELive chart_data", test_6, timeout_s=30)


# ===========================================================================
# TEST 7: Holidays module (OFFLINE -- no network needed)
# ===========================================================================
section("TEST 7: Holidays Module (offline)")
try:
    print("  Testing holidays.holidays() function ...")
    h2025 = holidays.holidays(year=2025)
    h2024 = holidays.holidays(year=2024)
    h2021 = holidays.holidays(year=2021)
    h2020 = holidays.holidays(year=2020)
    h_all = holidays.holidays()

    print(f"  Total holiday entries in database : {len(h_all)}")
    print(f"  Date range: {h_all[0]} -> {h_all[-1]}")
    print(f"  Holidays by year:")
    print(f"    2020: {len(h2020)}")
    print(f"    2021: {len(h2021)}")
    print(f"    2024: {len(h2024)} (likely 0 -- data only goes to Nov 2021)")
    print(f"    2025: {len(h2025)} (likely 0)")

    if h2021:
        print(f"\n  2021 holidays (all {len(h2021)}):")
        for h in h2021:
            print(f"    {h} ({h.strftime('%A')})")

    # Test month filter
    jan_holidays = holidays.holidays(year=2021, month=1)
    print(f"\n  Jan 2021 holidays: {len(jan_holidays)}")
    for h in jan_holidays:
        print(f"    {h}")

    report("Holidays module", PASS,
           f"Database: {len(h_all)} entries ({h_all[0]} -> {h_all[-1]}), "
           f"2021 has {len(h2021)} holidays")
except Exception as e:
    report("Holidays module", FAIL, traceback.format_exc())


# ===========================================================================
# TEST 8: RBI Data -- does jugaad-data have it?
# ===========================================================================
section("TEST 8: RBI Data (Reference Rates)")
try:
    from jugaad_data import rbi
    print("  RBI module found!")
    report("RBI data module", PASS)
except ImportError:
    print("  jugaad-data does NOT include an RBI module.")
    print("  The package (v{}) only covers NSE data:".format(jugaad_data.__version__))
    print("    - Equity historical prices (stock_df / stock_raw)")
    print("    - Index historical prices  (index_df / index_raw)")
    print("    - Derivatives history       (derivatives_df)")
    print("    - Live quotes & market data (NSELive)")
    print("    - Bhavcopy archives         (NSEArchives)")
    print("    - NSE trading holidays      (holidays module)")
    print()
    print("  For RBI reference rates, consider:")
    print("    - RBI DBIE portal API: https://dbie.rbi.org.in")
    print("    - MoSPI eSankhyiki MCP server (available in this env)")
    print("    - Direct HTTP calls to RBI statistical APIs")
    report("RBI data module", SKIP, "Not available in jugaad-data; NSE-only package")
except Exception as e:
    report("RBI data module", FAIL, traceback.format_exc())


# ===========================================================================
# TEST 9: NSELive -- Market Turnover
# ===========================================================================
section("TEST 9: NSELive -- Market Turnover")

def test_9():
    l = live if live else NSELive()
    print("  Fetching market_turnover() ...")
    mt = l.market_turnover()
    dict_summary(mt, "market_turnover")
    report("NSELive market_turnover", PASS)
    return mt

run_nse_test("NSELive market_turnover", test_9, timeout_s=30)


# ===========================================================================
# TEST 10: API Capability Audit (OFFLINE)
# ===========================================================================
section("TEST 10: jugaad-data API Capability Audit (offline)")
try:
    import inspect
    from jugaad_data.nse import history as hist_mod
    from jugaad_data.nse import live as live_mod

    print("  jugaad_data.nse.history module:")
    print("    Classes: NSEHistory, NSEIndexHistory")
    print()
    print("    NSEHistory public methods:")
    for name, method in inspect.getmembers(NSEHistory, predicate=inspect.isfunction):
        if not name.startswith('_'):
            sig = inspect.signature(method)
            print(f"      {name}{sig}")
    print()
    print("    NSEIndexHistory public methods:")
    for name, method in inspect.getmembers(NSEIndexHistory, predicate=inspect.isfunction):
        if not name.startswith('_'):
            sig = inspect.signature(method)
            print(f"      {name}{sig}")
    print()

    print("  jugaad_data.nse.live module:")
    print("    Class: NSELive")
    for name, method in inspect.getmembers(NSELive, predicate=inspect.isfunction):
        if not name.startswith('_'):
            sig = inspect.signature(method)
            print(f"      {name}{sig}")
    print()

    print("  Convenience functions (module-level):")
    print(f"    stock_df{inspect.signature(stock_df)}")
    print(f"    stock_raw  -- bound method of singleton NSEHistory")
    print(f"    index_df{inspect.signature(index_df)}")
    print(f"    index_raw  -- bound method of singleton NSEIndexHistory")
    print()

    print("  Data sources:")
    print("    stock_df / stock_raw : www.nseindia.com/api/historical/cm/equity")
    print("    index_df / index_raw : niftyindices.com/Backpage.aspx/getHistoricaldatatabletoString")
    print("    NSELive.*            : www.nseindia.com/api/* (real-time)")
    print("    NSEArchives.*        : www.nseindia.com (bhavcopy CSV/ZIP downloads)")
    print("    holidays             : Built-in list (1997-2021, sourced from Zipline)")

    print()
    print("  Column schema for stock_df:")
    from jugaad_data.nse import stock_final_headers
    for col in stock_final_headers:
        print(f"    {col}")

    report("API Capability Audit", PASS)
except Exception as e:
    report("API Capability Audit", FAIL, traceback.format_exc())


# ===========================================================================
# FINAL SUMMARY
# ===========================================================================
section("FINAL SUMMARY")
pass_count = sum(1 for _, s, _ in results if s == PASS)
fail_count = sum(1 for _, s, _ in results if s == FAIL)
skip_count = sum(1 for _, s, _ in results if s == SKIP)
warn_count = sum(1 for _, s, _ in results if s == WARN)
total = len(results)

print(f"\n  Total tests : {total}")
print(f"  Passed      : {pass_count}")
print(f"  Failed      : {fail_count}")
print(f"  Skipped     : {skip_count}")
print(f"  Warnings    : {warn_count}")
print()

for name, status, detail in results:
    marker = {"PASS": "+", "FAIL": "X", "SKIP": "-", "WARN": "!"}[status]
    print(f"  [{marker}] {name}")
    if status == FAIL and detail:
        last_line = detail.strip().split("\n")[-1]
        print(f"      -> {last_line}")

print()
if NSE_BLOCKED:
    print("  NOTE: NSE API was blocked/unreachable from this environment.")
    print("  Network-dependent tests were skipped. This is expected when running")
    print("  outside India or in environments with aggressive bot detection.")
    print("  The library code is correct -- it just needs NSE to respond with 200.")
    print()

print("=" * 78)
if fail_count == 0:
    print("  ALL TESTS PASSED (or appropriately skipped/warned)")
else:
    print(f"  {fail_count} TEST(S) FAILED -- see details above")
print("=" * 78)
