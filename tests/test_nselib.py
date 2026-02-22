"""
Comprehensive nselib data availability test for Vimta Labs (NSE: VIMTALABS).

Tests all relevant capital market functions exposed by nselib to determine
what data is available for this specific stock.
"""

import sys
import time
import traceback
from datetime import datetime, timedelta

import pandas as pd


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def separator(title: str) -> None:
    print(f"\n{'=' * 80}")
    print(f"  {title}")
    print(f"{'=' * 80}")


def print_result(df, label: str = "Result") -> None:
    """Pretty-print a DataFrame result with shape, columns, and sample rows."""
    if df is None:
        print(f"  [{label}] Returned None")
        return
    if isinstance(df, pd.DataFrame):
        if df.empty:
            print(f"  [{label}] Empty DataFrame (0 rows)")
            return
        print(f"  [{label}] Shape: {df.shape[0]} rows x {df.shape[1]} cols")
        print(f"  Columns: {list(df.columns)}")
        print(f"  --- First 5 rows ---")
        print(df.head(5).to_string(index=False))
    elif isinstance(df, (list, dict)):
        print(f"  [{label}] Type: {type(df).__name__}, Length: {len(df)}")
        print(f"  Sample: {str(df)[:500]}")
    else:
        print(f"  [{label}] Type: {type(df).__name__}")
        print(f"  Value: {str(df)[:500]}")


def run_test(fn, *args, label: str = "", **kwargs):
    """Run a function, capture result or error, with timing."""
    start = time.time()
    try:
        result = fn(*args, **kwargs)
        elapsed = time.time() - start
        print(f"  STATUS: SUCCESS ({elapsed:.1f}s)")
        print_result(result, label=label)
        return result
    except Exception as e:
        elapsed = time.time() - start
        print(f"  STATUS: ERROR ({elapsed:.1f}s)")
        print(f"  Error type: {type(e).__name__}")
        print(f"  Error message: {e}")
        traceback.print_exc(limit=2)
        return None


# ---------------------------------------------------------------------------
# Date helpers
# ---------------------------------------------------------------------------

SYMBOL = "VIMTALABS"
TODAY = datetime.now()
TODAY_STR = TODAY.strftime("%d-%m-%Y")
ONE_MONTH_AGO = (TODAY - timedelta(days=30)).strftime("%d-%m-%Y")
THREE_MONTHS_AGO = (TODAY - timedelta(days=90)).strftime("%d-%m-%Y")
SIX_MONTHS_AGO = (TODAY - timedelta(days=180)).strftime("%d-%m-%Y")
ONE_YEAR_AGO = (TODAY - timedelta(days=365)).strftime("%d-%m-%Y")

# For bhav copy - use a recent weekday (Friday if today is weekend)
def last_trading_day() -> str:
    d = TODAY - timedelta(days=1)
    while d.weekday() >= 5:  # skip Sat/Sun
        d -= timedelta(days=1)
    return d.strftime("%d-%m-%Y")

TRADE_DATE = last_trading_day()

print(f"Test Date Context:")
print(f"  Symbol       : {SYMBOL}")
print(f"  Today        : {TODAY_STR}")
print(f"  Trade Date   : {TRADE_DATE}")
print(f"  1 Month Ago  : {ONE_MONTH_AGO}")
print(f"  3 Months Ago : {THREE_MONTHS_AGO}")
print(f"  1 Year Ago   : {ONE_YEAR_AGO}")


# ===========================================================================
# Import nselib
# ===========================================================================

from nselib.capital_market import capital_market_data as cm


# ===========================================================================
# TEST 1: Equity List — confirm VIMTALABS exists on NSE
# ===========================================================================
separator("TEST 1: Equity List — Confirm VIMTALABS is listed on NSE")
equity_df = run_test(cm.equity_list, label="equity_list()")
if equity_df is not None and not equity_df.empty:
    # Search for VIMTALABS
    matches = equity_df[equity_df.apply(
        lambda row: row.astype(str).str.contains("VIMTA", case=False).any(), axis=1
    )]
    if not matches.empty:
        print(f"\n  >>> VIMTALABS found in equity list:")
        print(matches.to_string(index=False))
    else:
        print(f"\n  >>> WARNING: VIMTALABS NOT found in equity list!")
        print(f"      Searching for partial matches with 'VIMTA'...")


# ===========================================================================
# TEST 2: Price Volume Data (symbol-specific)
# ===========================================================================
separator("TEST 2: Price Volume Data — VIMTALABS (1M period)")
run_test(cm.price_volume_data, SYMBOL, period="1M", label="price_volume_data(1M)")

separator("TEST 2b: Price Volume Data — VIMTALABS (specific date range)")
run_test(
    cm.price_volume_data, SYMBOL,
    from_date=THREE_MONTHS_AGO, to_date=TODAY_STR,
    label="price_volume_data(3-month range)"
)


# ===========================================================================
# TEST 3: Price Volume AND Deliverable Position Data (symbol-specific)
# ===========================================================================
separator("TEST 3: Price Volume & Deliverable Position Data — VIMTALABS")
run_test(
    cm.price_volume_and_deliverable_position_data, SYMBOL,
    period="1M",
    label="price_volume_and_deliverable_position_data(1M)"
)


# ===========================================================================
# TEST 4: Deliverable Position Data (symbol-specific)
# ===========================================================================
separator("TEST 4: Deliverable Position Data — VIMTALABS")
run_test(
    cm.deliverable_position_data, SYMBOL,
    period="1M",
    label="deliverable_position_data(1M)"
)


# ===========================================================================
# TEST 5: Financial Results for Equity
# ===========================================================================
separator("TEST 5: Financial Results for Equity (Quarterly)")
fin_df = run_test(
    cm.financial_results_for_equity,
    period="3M",
    fin_period="Quarterly",
    label="financial_results_for_equity(Quarterly, 3M)"
)
if fin_df is not None and not fin_df.empty:
    vimta_rows = fin_df[fin_df.apply(
        lambda row: row.astype(str).str.contains("VIMTA", case=False).any(), axis=1
    )]
    if not vimta_rows.empty:
        print(f"\n  >>> VIMTALABS financial results found ({len(vimta_rows)} rows):")
        print(vimta_rows.to_string(index=False))
    else:
        print(f"\n  >>> VIMTALABS NOT found in quarterly results (last 3M)")

separator("TEST 5b: Financial Results for Equity (Annual)")
fin_annual = run_test(
    cm.financial_results_for_equity,
    period="1Y",
    fin_period="Annual",
    label="financial_results_for_equity(Annual, 1Y)"
)
if fin_annual is not None and not fin_annual.empty:
    vimta_rows = fin_annual[fin_annual.apply(
        lambda row: row.astype(str).str.contains("VIMTA", case=False).any(), axis=1
    )]
    if not vimta_rows.empty:
        print(f"\n  >>> VIMTALABS annual results found ({len(vimta_rows)} rows):")
        print(vimta_rows.to_string(index=False))
    else:
        print(f"\n  >>> VIMTALABS NOT found in annual results (last 1Y)")

separator("TEST 5c: Financial Results — Half-Yearly")
fin_hy = run_test(
    cm.financial_results_for_equity,
    period="1Y",
    fin_period="Half-Yearly",
    label="financial_results_for_equity(Half-Yearly, 1Y)"
)
if fin_hy is not None and not fin_hy.empty:
    vimta_rows = fin_hy[fin_hy.apply(
        lambda row: row.astype(str).str.contains("VIMTA", case=False).any(), axis=1
    )]
    if not vimta_rows.empty:
        print(f"\n  >>> VIMTALABS half-yearly results found ({len(vimta_rows)} rows):")
        print(vimta_rows.to_string(index=False))
    else:
        print(f"\n  >>> VIMTALABS NOT found in half-yearly results")


# ===========================================================================
# TEST 6: Bulk Deal Data
# ===========================================================================
separator("TEST 6: Bulk Deal Data")
bulk_df = run_test(
    cm.bulk_deal_data,
    period="1Y",
    label="bulk_deal_data(1Y)"
)
if bulk_df is not None and not bulk_df.empty:
    vimta_bulk = bulk_df[bulk_df.apply(
        lambda row: row.astype(str).str.contains("VIMTA", case=False).any(), axis=1
    )]
    if not vimta_bulk.empty:
        print(f"\n  >>> VIMTALABS bulk deals found ({len(vimta_bulk)} rows):")
        print(vimta_bulk.to_string(index=False))
    else:
        print(f"\n  >>> VIMTALABS NOT found in bulk deals (last 1Y)")
        print(f"      Total bulk deals in period: {len(bulk_df)}")


# ===========================================================================
# TEST 7: Block Deals Data
# ===========================================================================
separator("TEST 7: Block Deals Data")
block_df = run_test(
    cm.block_deals_data,
    period="1Y",
    label="block_deals_data(1Y)"
)
if block_df is not None and not block_df.empty:
    vimta_block = block_df[block_df.apply(
        lambda row: row.astype(str).str.contains("VIMTA", case=False).any(), axis=1
    )]
    if not vimta_block.empty:
        print(f"\n  >>> VIMTALABS block deals found ({len(vimta_block)} rows):")
        print(vimta_block.to_string(index=False))
    else:
        print(f"\n  >>> VIMTALABS NOT found in block deals (last 1Y)")
        print(f"      Total block deals in period: {len(block_df)}")


# ===========================================================================
# TEST 8: Corporate Actions for Equity
# ===========================================================================
separator("TEST 8: Corporate Actions for Equity")
corp_df = run_test(
    cm.corporate_actions_for_equity,
    period="1Y",
    label="corporate_actions_for_equity(1Y)"
)
if corp_df is not None and not corp_df.empty:
    vimta_corp = corp_df[corp_df.apply(
        lambda row: row.astype(str).str.contains("VIMTA", case=False).any(), axis=1
    )]
    if not vimta_corp.empty:
        print(f"\n  >>> VIMTALABS corporate actions found ({len(vimta_corp)} rows):")
        print(vimta_corp.to_string(index=False))
    else:
        print(f"\n  >>> VIMTALABS NOT found in corporate actions (last 1Y)")
        print(f"      Total corporate actions in period: {len(corp_df)}")


# ===========================================================================
# TEST 9: Event Calendar for Equity
# ===========================================================================
separator("TEST 9: Event Calendar for Equity")
event_df = run_test(
    cm.event_calendar_for_equity,
    period="3M",
    label="event_calendar_for_equity(3M)"
)
if event_df is not None and not event_df.empty:
    vimta_event = event_df[event_df.apply(
        lambda row: row.astype(str).str.contains("VIMTA", case=False).any(), axis=1
    )]
    if not vimta_event.empty:
        print(f"\n  >>> VIMTALABS events found ({len(vimta_event)} rows):")
        print(vimta_event.to_string(index=False))
    else:
        print(f"\n  >>> VIMTALABS NOT found in event calendar (last 3M)")


# ===========================================================================
# TEST 10: Bhav Copy (full market snapshot for a single day)
# ===========================================================================
separator(f"TEST 10: Bhav Copy Equities — {TRADE_DATE}")
bhav_df = run_test(
    cm.bhav_copy_equities, TRADE_DATE,
    label=f"bhav_copy_equities({TRADE_DATE})"
)
if bhav_df is not None and not bhav_df.empty:
    vimta_bhav = bhav_df[bhav_df.apply(
        lambda row: row.astype(str).str.contains("VIMTA", case=False).any(), axis=1
    )]
    if not vimta_bhav.empty:
        print(f"\n  >>> VIMTALABS in bhav copy:")
        print(vimta_bhav.to_string(index=False))
    else:
        print(f"\n  >>> VIMTALABS NOT found in bhav copy for {TRADE_DATE}")


# ===========================================================================
# TEST 11: Bhav Copy with Delivery
# ===========================================================================
separator(f"TEST 11: Bhav Copy with Delivery — {TRADE_DATE}")
bhav_del_df = run_test(
    cm.bhav_copy_with_delivery, TRADE_DATE,
    label=f"bhav_copy_with_delivery({TRADE_DATE})"
)
if bhav_del_df is not None and not bhav_del_df.empty:
    vimta_bhav_del = bhav_del_df[bhav_del_df.apply(
        lambda row: row.astype(str).str.contains("VIMTA", case=False).any(), axis=1
    )]
    if not vimta_bhav_del.empty:
        print(f"\n  >>> VIMTALABS in bhav copy (with delivery):")
        print(vimta_bhav_del.to_string(index=False))
    else:
        print(f"\n  >>> VIMTALABS NOT found in bhav copy with delivery for {TRADE_DATE}")


# ===========================================================================
# TEST 12: Short Selling Data
# ===========================================================================
separator("TEST 12: Short Selling Data")
short_df = run_test(
    cm.short_selling_data,
    period="1M",
    label="short_selling_data(1M)"
)
if short_df is not None and not short_df.empty:
    vimta_short = short_df[short_df.apply(
        lambda row: row.astype(str).str.contains("VIMTA", case=False).any(), axis=1
    )]
    if not vimta_short.empty:
        print(f"\n  >>> VIMTALABS short selling data found ({len(vimta_short)} rows):")
        print(vimta_short.to_string(index=False))
    else:
        print(f"\n  >>> VIMTALABS NOT found in short selling data (last 1M)")


# ===========================================================================
# TEST 13: 52-Week High/Low Report
# ===========================================================================
separator(f"TEST 13: 52-Week High/Low Report — {TRADE_DATE}")
wk52_df = run_test(
    cm.week_52_high_low_report, TRADE_DATE,
    label=f"week_52_high_low_report({TRADE_DATE})"
)
if wk52_df is not None and not wk52_df.empty:
    vimta_52 = wk52_df[wk52_df.apply(
        lambda row: row.astype(str).str.contains("VIMTA", case=False).any(), axis=1
    )]
    if not vimta_52.empty:
        print(f"\n  >>> VIMTALABS in 52-week high/low report:")
        print(vimta_52.to_string(index=False))
    else:
        print(f"\n  >>> VIMTALABS NOT in 52-week high/low on {TRADE_DATE}")


# ===========================================================================
# TEST 14: VaR (Value at Risk) data
# ===========================================================================
separator(f"TEST 14: VaR — End of Day — {TRADE_DATE}")
var_df = run_test(
    cm.var_end_of_day, TRADE_DATE, label=f"var_end_of_day({TRADE_DATE})"
)
if var_df is not None and not var_df.empty:
    vimta_var = var_df[var_df.apply(
        lambda row: row.astype(str).str.contains("VIMTA", case=False).any(), axis=1
    )]
    if not vimta_var.empty:
        print(f"\n  >>> VIMTALABS VaR data:")
        print(vimta_var.to_string(index=False))
    else:
        print(f"\n  >>> VIMTALABS NOT found in VaR end-of-day data")


# ===========================================================================
# TEST 15: Most Active Equities (by value and volume)
# ===========================================================================
separator("TEST 15: Most Active Equities (by value)")
active_val = run_test(
    cm.most_active_equities, fetch_by="value",
    label="most_active_equities(value)"
)
if active_val is not None and not active_val.empty:
    vimta_active = active_val[active_val.apply(
        lambda row: row.astype(str).str.contains("VIMTA", case=False).any(), axis=1
    )]
    if not vimta_active.empty:
        print(f"\n  >>> VIMTALABS is among most active by value!")
        print(vimta_active.to_string(index=False))
    else:
        print(f"\n  >>> VIMTALABS NOT among most active (expected for small-cap)")


# ===========================================================================
# TEST 16: PE Ratio report
# ===========================================================================
separator(f"TEST 16: PE Ratio Report — {TRADE_DATE}")
pe_df = run_test(
    cm.pe_ratio, TRADE_DATE,
    label=f"pe_ratio({TRADE_DATE})"
)
if pe_df is not None and not pe_df.empty:
    print(f"  Note: PE ratio report is stock-level! Columns: {list(pe_df.columns)}")
    vimta_pe = pe_df[pe_df.apply(
        lambda row: row.astype(str).str.contains("VIMTA", case=False).any(), axis=1
    )]
    if not vimta_pe.empty:
        print(f"\n  >>> VIMTALABS PE ratio data:")
        print(vimta_pe.to_string(index=False))
    else:
        print(f"\n  >>> VIMTALABS NOT found in PE ratio report for {TRADE_DATE}")


# ===========================================================================
# TEST 17: SME-related (Vimta is mainboard, but test anyway)
# ===========================================================================
separator("TEST 17: SME Bhav Copy (Vimta is mainboard — expect no match)")
try:
    sme_df = run_test(
        cm.bhav_copy_sme, TRADE_DATE,
        label=f"bhav_copy_sme({TRADE_DATE})"
    )
    if sme_df is not None and not sme_df.empty:
        vimta_sme = sme_df[sme_df.apply(
            lambda row: row.astype(str).str.contains("VIMTA", case=False).any(), axis=1
        )]
        if not vimta_sme.empty:
            print(f"\n  >>> Unexpected: VIMTALABS found in SME bhav copy!")
        else:
            print(f"\n  >>> Correctly NOT found in SME bhav copy.")
except Exception as e:
    print(f"  SME bhav copy test skipped: {e}")


# ===========================================================================
# SUMMARY
# ===========================================================================
separator("SUMMARY: nselib Data Availability for VIMTALABS")
print("""
  SYMBOL-SPECIFIC FUNCTIONS (take VIMTALABS directly):
    - price_volume_data(symbol)                                 -> Historical OHLCV
    - price_volume_and_deliverable_position_data(symbol)        -> OHLCV + delivery %
    - deliverable_position_data(symbol)                         -> Delivery data

  MARKET-WIDE FUNCTIONS (must filter for VIMTALABS in results):
    - financial_results_for_equity()   -> Quarterly/Annual/HY financial filings
    - bulk_deal_data()                 -> Bulk deals (if any for VIMTALABS)
    - block_deals_data()               -> Block deals (if any for VIMTALABS)
    - corporate_actions_for_equity()   -> Dividends, splits, bonuses, etc.
    - event_calendar_for_equity()      -> Board meetings, AGMs, results dates
    - bhav_copy_equities(date)         -> Full market snapshot for a day
    - bhav_copy_with_delivery(date)    -> Snapshot + delivery data
    - short_selling_data()             -> Short selling (if any for VIMTALABS)
    - week_52_high_low_report(date)    -> 52-wk highs/lows (if VIMTALABS hit one)
    - var_end_of_day()                 -> Value at Risk data

  ALSO AVAILABLE:
    - pe_ratio(date)                   -> Stock-level PE ratios (VIMTALABS included!)
    - var_end_of_day(date)             -> Value at Risk data

  NOT USEFUL FOR VIMTALABS:
    - most_active_*     -> Unlikely for small-cap
    - FnO functions     -> VIMTALABS is NOT in F&O segment
    - SME functions     -> VIMTALABS is mainboard

  Script completed successfully.
""")
