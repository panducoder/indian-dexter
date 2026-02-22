#!/usr/bin/env python3
"""
Comprehensive yfinance data availability test for Vimta Labs (Indian small-cap).
Tests both NSE (.NS) and BSE (.BO) tickers across all data categories.

Run: python3 test_yfinance.py
"""

import yfinance as yf
import pandas as pd
import sys
from datetime import datetime

# ─────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────

SEPARATOR = "=" * 80
SUB_SEP = "-" * 60


def banner(title: str):
    print(f"\n{SEPARATOR}")
    print(f"  {title}")
    print(SEPARATOR)


def sub_banner(title: str):
    print(f"\n{SUB_SEP}")
    print(f"  {title}")
    print(SUB_SEP)


def safe_test(label: str, func):
    """Run a test function, catch any exception, and report cleanly."""
    try:
        result = func()
        return result
    except Exception as e:
        print(f"\n  [{label}] ERROR: {type(e).__name__}: {e}")
        return None


def report_dataframe(label: str, df):
    """Print a concise report for a DataFrame-like result."""
    if df is None:
        print(f"  [{label}] Data returned: NO (None)")
        return
    if isinstance(df, pd.DataFrame):
        if df.empty:
            print(f"  [{label}] Data returned: NO (empty DataFrame)")
        else:
            print(f"  [{label}] Data returned: YES")
            print(f"  [{label}] Shape: {df.shape[0]} rows x {df.shape[1]} columns")
            print(f"  [{label}] Columns: {list(df.columns)[:10]}")
            if hasattr(df.index, 'tolist'):
                idx = df.index.tolist()
                print(f"  [{label}] Index (dates/labels): {idx[:6]}")
            print(f"  [{label}] Sample (first 3 rows):")
            sample = df.head(3).to_string().split("\n")
            for line in sample:
                print(f"           {line}")
    elif isinstance(df, pd.Series):
        if df.empty:
            print(f"  [{label}] Data returned: NO (empty Series)")
        else:
            print(f"  [{label}] Data returned: YES")
            print(f"  [{label}] Length: {len(df)}")
            print(f"  [{label}] Sample (first 5):")
            sample = df.head(5).to_string().split("\n")
            for line in sample:
                print(f"           {line}")
    elif isinstance(df, dict):
        if not df:
            print(f"  [{label}] Data returned: NO (empty dict)")
        else:
            print(f"  [{label}] Data returned: YES")
            print(f"  [{label}] Keys ({len(df)}): {list(df.keys())[:15]}")
            for k, v in list(df.items())[:8]:
                print(f"           {k}: {v}")
    else:
        print(f"  [{label}] Data returned: YES (type={type(df).__name__})")
        print(f"  [{label}] Value: {str(df)[:300]}")


# ─────────────────────────────────────────────────────────────────────
# Test Functions
# ─────────────────────────────────────────────────────────────────────

def test_basic_info(stock, ticker_label):
    sub_banner(f"1. Basic Info — {ticker_label}")

    def _get():
        info = stock.info
        return info

    info = safe_test("info", _get)
    if info and isinstance(info, dict):
        print(f"  [info] Data returned: YES")
        print(f"  [info] Total keys: {len(info)}")

        key_fields = [
            "shortName", "longName", "sector", "industry",
            "marketCap", "currentPrice", "previousClose",
            "fiftyTwoWeekHigh", "fiftyTwoWeekLow", "beta",
            "trailingPE", "forwardPE", "dividendYield",
            "bookValue", "priceToBook", "returnOnEquity",
            "totalRevenue", "revenuePerShare", "profitMargins",
            "debtToEquity", "freeCashflow", "operatingCashflow",
            "fullTimeEmployees", "website", "country", "exchange",
        ]
        print(f"\n  Key fields check:")
        for key in key_fields:
            val = info.get(key, "<<MISSING>>")
            status = "YES" if val != "<<MISSING>>" and val is not None else "NO"
            print(f"    {key:30s} : {status:4s} | {str(val)[:60]}")
    elif info is None:
        print(f"  [info] Data returned: NO")


def test_income_statement(stock, ticker_label):
    sub_banner(f"2. Income Statements — {ticker_label}")

    # Annual
    def _annual():
        return stock.financials
    annual = safe_test("annual_financials", _annual)
    report_dataframe("annual_financials", annual)

    # Quarterly
    def _quarterly():
        return stock.quarterly_financials
    quarterly = safe_test("quarterly_financials", _quarterly)
    report_dataframe("quarterly_financials", quarterly)


def test_balance_sheet(stock, ticker_label):
    sub_banner(f"3. Balance Sheet — {ticker_label}")

    def _annual():
        return stock.balance_sheet
    annual = safe_test("annual_balance_sheet", _annual)
    report_dataframe("annual_balance_sheet", annual)

    def _quarterly():
        return stock.quarterly_balance_sheet
    quarterly = safe_test("quarterly_balance_sheet", _quarterly)
    report_dataframe("quarterly_balance_sheet", quarterly)


def test_cashflow(stock, ticker_label):
    sub_banner(f"4. Cash Flow — {ticker_label}")

    def _annual():
        return stock.cashflow
    annual = safe_test("annual_cashflow", _annual)
    report_dataframe("annual_cashflow", annual)

    def _quarterly():
        return stock.quarterly_cashflow
    quarterly = safe_test("quarterly_cashflow", _quarterly)
    report_dataframe("quarterly_cashflow", quarterly)


def test_analyst_estimates(stock, ticker_label):
    sub_banner(f"5. Analyst Estimates & Recommendations — {ticker_label}")

    # Analyst price targets
    def _apt():
        return stock.analyst_price_targets
    apt = safe_test("analyst_price_targets", _apt)
    report_dataframe("analyst_price_targets", apt)

    # Recommendations
    def _rec():
        return stock.recommendations
    rec = safe_test("recommendations", _rec)
    report_dataframe("recommendations", rec)

    # Earnings estimate
    def _ee():
        return stock.earnings_estimate
    ee = safe_test("earnings_estimate", _ee)
    report_dataframe("earnings_estimate", ee)

    # Revenue estimate
    def _re():
        return stock.revenue_estimate
    re_data = safe_test("revenue_estimate", _re)
    report_dataframe("revenue_estimate", re_data)

    # Upgrades/downgrades
    def _ud():
        return stock.upgrades_downgrades
    ud = safe_test("upgrades_downgrades", _ud)
    report_dataframe("upgrades_downgrades", ud)


def test_historical_prices(stock, ticker_label):
    sub_banner(f"6. Historical Prices — {ticker_label}")

    def _hist():
        return stock.history(period="5y")
    hist = safe_test("history_5y", _hist)
    if hist is not None and isinstance(hist, pd.DataFrame) and not hist.empty:
        print(f"  [history_5y] Data returned: YES")
        print(f"  [history_5y] Shape: {hist.shape[0]} rows x {hist.shape[1]} columns")
        print(f"  [history_5y] Date range: {hist.index.min()} to {hist.index.max()}")
        print(f"  [history_5y] Columns: {list(hist.columns)}")
        print(f"  [history_5y] First 3 rows:")
        sample = hist.head(3).to_string().split("\n")
        for line in sample:
            print(f"           {line}")
        print(f"  [history_5y] Last 3 rows:")
        sample = hist.tail(3).to_string().split("\n")
        for line in sample:
            print(f"           {line}")
    else:
        report_dataframe("history_5y", hist)

    # Also test max period
    def _hist_max():
        return stock.history(period="max")
    hist_max = safe_test("history_max", _hist_max)
    if hist_max is not None and isinstance(hist_max, pd.DataFrame) and not hist_max.empty:
        print(f"\n  [history_max] Data returned: YES")
        print(f"  [history_max] Shape: {hist_max.shape[0]} rows x {hist_max.shape[1]} columns")
        print(f"  [history_max] Date range: {hist_max.index.min()} to {hist_max.index.max()}")
    else:
        report_dataframe("history_max", hist_max)


def test_dividends_splits(stock, ticker_label):
    sub_banner(f"7. Dividends & Splits — {ticker_label}")

    def _div():
        return stock.dividends
    div = safe_test("dividends", _div)
    report_dataframe("dividends", div)

    def _spl():
        return stock.splits
    spl = safe_test("splits", _spl)
    report_dataframe("splits", spl)


def test_earnings_dates(stock, ticker_label):
    sub_banner(f"8. Earnings Dates — {ticker_label}")

    def _ed():
        return stock.earnings_dates
    ed = safe_test("earnings_dates", _ed)
    report_dataframe("earnings_dates", ed)


def test_holders(stock, ticker_label):
    sub_banner(f"9. Major Holders — {ticker_label}")

    def _mh():
        return stock.major_holders
    mh = safe_test("major_holders", _mh)
    report_dataframe("major_holders", mh)

    def _ih():
        return stock.institutional_holders
    ih = safe_test("institutional_holders", _ih)
    report_dataframe("institutional_holders", ih)

    def _mfh():
        return stock.mutualfund_holders
    mfh = safe_test("mutualfund_holders", _mfh)
    report_dataframe("mutualfund_holders", mfh)

    def _insidert():
        return stock.insider_transactions
    insidert = safe_test("insider_transactions", _insidert)
    report_dataframe("insider_transactions", insidert)


# ─────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────

def run_all_tests(ticker_symbol: str, ticker_label: str):
    banner(f"TESTING TICKER: {ticker_symbol} ({ticker_label})")
    print(f"  Timestamp: {datetime.now().isoformat()}")
    print(f"  yfinance version: {yf.__version__}")

    stock = yf.Ticker(ticker_symbol)

    test_basic_info(stock, ticker_label)
    test_income_statement(stock, ticker_label)
    test_balance_sheet(stock, ticker_label)
    test_cashflow(stock, ticker_label)
    test_analyst_estimates(stock, ticker_label)
    test_historical_prices(stock, ticker_label)
    test_dividends_splits(stock, ticker_label)
    test_earnings_dates(stock, ticker_label)
    test_holders(stock, ticker_label)


def main():
    print("\n" + "=" * 80)
    print("  YFINANCE DATA AVAILABILITY TEST — VIMTA LABS")
    print("  A small-cap Indian company listed on NSE and BSE")
    print("=" * 80)

    tickers = [
        ("VIMTALABS.NS", "NSE (National Stock Exchange)"),
        ("VIMTALABS.BO", "BSE (Bombay Stock Exchange)"),
    ]

    results_summary = {}

    for ticker_symbol, ticker_label in tickers:
        run_all_tests(ticker_symbol, ticker_label)
        results_summary[ticker_symbol] = ticker_label

    # ─────────────────────────────────────────────────────────────────
    # Comparison Summary
    # ─────────────────────────────────────────────────────────────────
    banner("COMPARISON SUMMARY: .NS vs .BO")
    print("""
  This test checked both NSE (.NS) and BSE (.BO) tickers for Vimta Labs.
  Scroll up to see detailed results for each ticker.

  Key things to compare:
  - Do both tickers return the same fundamental data?
  - Are there coverage gaps for analyst estimates (common for small-caps)?
  - How far back does historical price data go?
  - Are earnings dates, holders, and dividends available?

  For Indian small-cap stocks, it is common for:
  - Analyst estimates to be EMPTY (no coverage)
  - Institutional holder data to be sparse
  - BSE and NSE data to be nearly identical for fundamentals
  - Historical prices to go back 15-20+ years on BSE
""")

    print(f"\nDone. Test completed at {datetime.now().isoformat()}")


if __name__ == "__main__":
    main()
