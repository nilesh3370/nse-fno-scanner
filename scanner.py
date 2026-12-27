"""
NSE Equity & MCX Commodity Option-Seller Quantitative Screener v7
Institutional-Grade Multi-Factor Engine:
  1. Expanded Universe: 100+ liquid NSE F&O stocks + MCX Mini (GOLDM, SILVERM, CRUDEOILM)
  2. Live Market Pulse: Nifty 50 (^NSEI), India VIX (^INDIAVIX), Market Breadth, Sector Strength
  3. 90-Day ISO-Dated OHLCV Candles (YYYY-MM-DD) for TradingView Lightweight Charts v5
  4. Event-Risk Shield: Flags earnings/results, RBI/FOMC/OPEC, or news shock catalysts
  5. Transparent Scan History (`history.json`): Tracks daily 9 AM IST top setups & grades
     whether prior picks held inside their 1-Sigma safety zones
  6. Full Universe Export (`all_stocks`) for instant mobile typeahead search & Sector Heatmap
  7. Strict Bullish-Only vs Bearish-Only separation + Dual Expiry (<=45 DTE Next Month rule)
"""

import calendar
import json
import math
import os
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
import numpy as np
import pandas as pd
import yfinance as yf

NSE_HOLIDAYS = {
    date(2026, 1, 15), date(2026, 1, 26), date(2026, 3, 3), date(2026, 3, 26),
    date(2026, 3, 31), date(2026, 4, 3), date(2026, 4, 14), date(2026, 5, 1),
    date(2026, 5, 28), date(2026, 6, 26), date(2026, 9, 14), date(2026, 10, 2),
    date(2026, 10, 20), date(2026, 11, 10), date(2026, 11, 24), date(2026, 12, 25),
    date(2027, 1, 26), date(2027, 3, 26), date(2027, 4, 14), date(2027, 5, 1),
    date(2027, 8, 15), date(2027, 10, 2), date(2027, 11, 8), date(2027, 12, 25),
}

FNO_UNIVERSE = [
    ("RELIANCE", "Reliance Industries", "Energy & Telecom", 500),
    ("TCS", "Tata Consultancy Services", "IT Services", 175),
    ("HDFCBANK", "HDFC Bank Ltd.", "Private Banking", 550),
    ("ICICIBANK", "ICICI Bank Ltd.", "Private Banking", 700),
    ("BHARTIARTL", "Bharti Airtel Ltd.", "Telecom", 475),
    ("INFY", "Infosys Ltd.", "IT Services", 400),
    ("SBIN", "State Bank of India", "PSU Banking", 750),
    ("LT", "Larsen & Toubro", "Infrastructure", 150),
    ("ITC", "ITC Ltd.", "FMCG", 1600),
    ("BAJFINANCE", "Bajaj Finance Ltd.", "NBFC", 125),
    ("HINDUNILVR", "Hindustan Unilever", "FMCG", 300),
    ("AXISBANK", "Axis Bank Ltd.", "Private Banking", 625),
    ("KOTAKBANK", "Kotak Mahindra Bank", "Private Banking", 400),
    ("SUNPHARMA", "Sun Pharma Inds.", "Pharma", 350),
    ("M&M", "Mahindra & Mahindra", "Automobile", 350),
    ("MARUTI", "Maruti Suzuki India", "Automobile", 50),
    ("NTPC", "NTPC Ltd.", "Power / PSU", 1500),
    ("HCLTECH", "HCL Technologies", "IT Services", 350),
    ("TITAN", "Titan Company Ltd.", "Consumer", 175),
    ("ULTRACEMCO", "UltraTech Cement", "Cement", 50),
    ("ONGC", "ONGC Ltd.", "Oil & Gas / PSU", 1925),
    ("BAJAJFINSV", "Bajaj Finserv Ltd.", "Financial Services", 500),
    ("ADANIPORTS", "Adani Ports & SEZ", "Infrastructure", 400),
    ("ADANIENT", "Adani Enterprises", "Conglomerate", 300),
    ("POWERGRID", "Power Grid Corp.", "Power / PSU", 1800),
    ("COALINDIA", "Coal India Ltd.", "Mining / PSU", 1050),
    ("TATAMOTORS", "Tata Motors Ltd.", "Automobile", 550),
    ("ASIANPAINT", "Asian Paints Ltd.", "Paints", 200),
    ("BAJAJ-AUTO", "Bajaj Auto Ltd.", "Automobile", 75),
    ("TATASTEEL", "Tata Steel Ltd.", "Metals", 5500),
    ("JSWSTEEL", "JSW Steel Ltd.", "Metals", 675),
    ("HINDALCO", "Hindalco Industries", "Metals", 1400),
    ("GRASIM", "Grasim Industries", "Cement", 250),
    ("TRENT", "Trent Ltd.", "Retail", 100),
    ("BEL", "Bharat Electronics", "Defence / PSU", 2850),
    ("SHRIRAMFIN", "Shriram Finance Ltd.", "NBFC", 300),
    ("TECHM", "Tech Mahindra Ltd.", "IT Services", 600),
    ("WIPRO", "Wipro Ltd.", "IT Services", 1500),
    ("EICHERMOT", "Eicher Motors Ltd.", "Automobile", 175),
    ("NESTLEIND", "Nestle India Ltd.", "FMCG", 200),
    ("CIPLA", "Cipla Ltd.", "Pharma", 650),
    ("DRREDDY", "Dr. Reddy's Labs", "Pharma", 625),
    ("APOLLOHOSP", "Apollo Hospitals", "Healthcare", 125),
    ("INDUSINDBK", "IndusInd Bank Ltd.", "Private Banking", 500),
    ("TATACONSUM", "Tata Consumer Products", "FMCG", 450),
    ("HEROMOTOCO", "Hero MotoCorp Ltd.", "Automobile", 150),
    ("SBILIFE", "SBI Life Insurance", "Insurance", 375),
    ("HDFCLIFE", "HDFC Life Insurance", "Insurance", 1100),
    ("JIOFIN", "Jio Financial Services", "Financial Services", 1650),
    ("INDIGO", "InterGlobe Aviation", "Aviation", 150),
    ("HAL", "Hindustan Aeronautics", "Defence / PSU", 150),
    ("BHEL", "Bharat Heavy Electricals", "Capital Goods", 2625),
    ("DLF", "DLF Ltd.", "Real Estate", 825),
    ("VEDL", "Vedanta Ltd.", "Metals", 1150),
    ("BANKBARODA", "Bank of Baroda", "PSU Banking", 2925),
    ("PNB", "Punjab National Bank", "PSU Banking", 8000),
    ("CANBK", "Canara Bank", "PSU Banking", 6750),
    ("UNIONBANK", "Union Bank of India", "PSU Banking", 3000),
    ("FEDERALBNK", "Federal Bank Ltd.", "Private Banking", 5000),
    ("IDFCFIRSTB", "IDFC First Bank", "Private Banking", 7500),
    ("CHOLAFIN", "Cholamandalam Inv.", "NBFC", 625),
    ("MUTHOOTFIN", "Muthoot Finance Ltd.", "NBFC", 275),
    ("PFC", "Power Finance Corp.", "NBFC", 1300),
    ("RECLTD", "REC Ltd.", "NBFC", 1000),
    ("IRFC", "Indian Railway Finance", "NBFC", 4250),
    ("PERSISTENT", "Persistent Systems", "IT Services", 200),
    ("COFORGE", "Coforge Ltd.", "IT Services", 375),
    ("LTIM", "LTIMindtree Ltd.", "IT Services", 150),
    ("MPHASIS", "Mphasis Ltd.", "IT Services", 275),
    ("DIVISLAB", "Divi's Laboratories", "Pharma", 200),
    ("LUPIN", "Lupin Ltd.", "Pharma", 425),
    ("AUROPHARMA", "Aurobindo Pharma", "Pharma", 550),
    ("ZYDUSLIFE", "Zydus Lifesciences", "Pharma", 900),
    ("TVSMOTOR", "TVS Motor Company", "Automobile", 350),
    ("ASHOKLEY", "Ashok Leyland Ltd.", "Automobile", 2500),
    ("MOTHERSON", "Samvardhana Motherson", "Automobile", 3500),
    ("BOSCHLTD", "Bosch Ltd.", "Automobile", 25),
    ("MARICO", "Marico Ltd.", "FMCG", 1200),
    ("DABUR", "Dabur India Ltd.", "FMCG", 1250),
    ("GODREJCP", "Godrej Consumer Prod.", "FMCG", 500),
    ("COLPAL", "Colgate-Palmolive", "FMCG", 225),
    ("BRITANNIA", "Britannia Industries", "FMCG", 100),
    ("PIDILITIND", "Pidilite Industries", "Chemicals", 250),
    ("SRF", "SRF Ltd.", "Chemicals", 250),
    ("INDHOTEL", "Indian Hotels Co.", "Hospitality", 1000),
    ("SIEMENS", "Siemens Ltd.", "Capital Goods", 150),
    ("ABB", "ABB India Ltd.", "Capital Goods", 125),
    ("CUMMINSIND", "Cummins India Ltd.", "Capital Goods", 300),
    ("POLYCAB", "Polycab India Ltd.", "Capital Goods", 125),
    ("HAVELLS", "Havells India Ltd.", "Consumer", 500),
    ("VOLTAS", "Voltas Ltd.", "Consumer", 300),
    ("DIXON", "Dixon Technologies", "Electronics EMS", 50),
    ("AMBUJACEM", "Ambuja Cements Ltd.", "Cement", 900),
    ("ACC", "ACC Ltd.", "Cement", 300),
    ("SHREECEM", "Shree Cement Ltd.", "Cement", 25),
    ("APLAPOLLO", "APL Apollo Tubes", "Metals", 350),
    ("SAIL", "Steel Authority of India", "Metals", 4000),
    ("GAIL", "GAIL (India) Ltd.", "Oil & Gas / PSU", 2575),
    ("BPCL", "Bharat Petroleum Corp.", "Oil & Gas / PSU", 1800),
    ("TATAPOWER", "Tata Power Co. Ltd.", "Power / PSU", 1350),
    ("PAGEIND", "Page Industries", "Retail", 15),
    ("NAUKRI", "Info Edge (India)", "Internet", 150),
    ("ZOMATO", "Eternal / Zomato Ltd.", "Internet", 2000),
    ("LODHA", "Macrotech Developers", "Real Estate", 450),
    ("GODREJPROP", "Godrej Properties", "Real Estate", 225),
]

POSITIVE_KEYWORDS = {
    "surge": 2.4, "surges": 2.4, "rally": 2.2, "rallies": 2.2, "all-time high": 2.8,
    "record high": 2.6, "52-week high": 2.4, "breakout": 2.2, "profit jump": 2.8,
    "profit surges": 2.8, "beats estimates": 2.8, "beat estimates": 2.8, "strong q": 2.0,
    "upgrade": 2.5, "upgrades": 2.5, "buy rating": 2.4, "target raised": 2.4,
    "order win": 2.6, "wins order": 2.6, "contract win": 2.5, "bagged order": 2.5,
    "buyback": 2.4, "dividend": 1.6, "expansion": 1.8, "approval": 2.0,
    "margin expansion": 2.4, "robust": 1.8, "outperform": 2.2, "gainers": 1.8,
    "growth": 1.3, "tops": 1.4,
}

NEGATIVE_KEYWORDS = {
    "plunge": -3.0, "plunges": -3.0, "slump": -2.8, "slumps": -2.8, "tumble": -2.6,
    "tumbles": -2.6, "crash": -3.0, "crashes": -3.0, "falls": -2.0, "fall": -1.8,
    "drops": -2.0, "drop": -1.8, "downgrade": -2.6, "downgrades": -2.6,
    "sell rating": -2.6, "cut target": -2.4, "cuts target": -2.4, "misses estimates": -2.8,
    "loss": -2.2, "profit falls": -2.6, "profit drops": -2.6, "margin pressure": -2.4,
    "weak demand": -2.2, "sluggish": -2.0, "sebi": -2.2, "probe": -2.5,
    "penalty": -2.4, "fraud": -3.0, "default": -3.0, "ofs": -2.2,
    "stake sale": -1.8, "overhang": -2.0, "breakdown": -2.2, "bleed": -2.4,
    "drags": -1.8, "underperform": -2.2, "de-rating": -2.4, "losers": -2.0,
}

EVENT_SHOCK_KW = {
    "earnings": "Earnings Watch", "q3 results": "Q3 Results", "q4 results": "Q4 Results",
    "q1 results": "Q1 Results", "q2 results": "Q2 Results", "sebi probe": "Regulatory Alert",
    "fraud": "Governance Alert", "merger": "Corporate Action", "open offer": "Open Offer",
    "ofs": "OFS Supply Risk", "war": "Geopolitical Risk", "fomc": "FOMC Macro Event",
    "fed": "US Fed Risk", "rbi": "RBI Policy", "opec": "OPEC Event", "eia": "EIA Inventory",
}


def norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def classify_5_tier(signed_score: int):
    if signed_score >= 55:
        return "Extreme Bullish", "extreme_bullish", "bullish"
    if signed_score >= 22:
        return "Bullish", "bullish", "bullish"
    if signed_score <= -55:
        return "Extreme Bearish", "extreme_bearish", "bearish"
    if signed_score <= -22:
        return "Bearish", "bearish", "bearish"
    return "Neutral", "neutral", "neutral"


def get_nse_monthly_expiry(year: int, month: int) -> date:
    last_day = calendar.monthrange(year, month)[1]
    d = date(year, month, last_day)
    while d.weekday() != 1:
        d -= timedelta(days=1)
    while d.weekday() >= 5 or d in NSE_HOLIDAYS:
        d -= timedelta(days=1)
    return d


def compute_expiry_schedule(today: date) -> dict:
    y, m = today.year, today.month
    curr_exp = get_nse_monthly_expiry(y, m)
    if curr_exp < today:
        m += 1
        if m > 12:
            m = 1
            y += 1
        curr_exp = get_nse_monthly_expiry(y, m)

    ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
    next_exp = get_nse_monthly_expiry(ny, nm)

    curr_dte = max(0, (curr_exp - today).days)
    next_dte = max(1, (next_exp - today).days)

    if next_dte <= 45:
        recommended = "next"
        rule_reason = (
            f"Next monthly expiry ({next_exp.strftime('%d %b %Y')}) is {next_dte} days away (≤ 45 days) — "
            f"selecting Next Month series for smoother theta decay and lower gamma sensitivity."
        )
    else:
        recommended = "current"
        rule_reason = (
            f"Next monthly expiry ({next_exp.strftime('%d %b %Y')}) is {next_dte} days away (> 45 days) — "
            f"selecting Current Month series ({curr_exp.strftime('%d %b %Y')}, {curr_dte} DTE)."
        )

    return {
        "current_month": {
            "code": "current",
            "label": curr_exp.strftime("%b %Y Expiry"),
            "date": curr_exp.strftime("%d %b %Y (%a)"),
            "dte": curr_dte,
        },
        "next_month": {
            "code": "next",
            "label": next_exp.strftime("%b %Y Expiry"),
            "date": next_exp.strftime("%d %b %Y (%a)"),
            "dte": next_dte,
        },
        "recommended": recommended,
        "rule_reason": rule_reason,
    }


def strike_step(price: float) -> int:
    if price < 250: return 5
    if price < 600: return 10
    if price < 1500: return 20
    if price < 4000: return 50
    if price < 10000: return 100
    return 500


def round_to_step(value: float, step: int, direction: str = "nearest") -> int:
    if direction == "down":
        return int(math.floor(value / step) * step)
    if direction == "up":
        return int(math.ceil(value / step) * step)
    return int(round(value / step) * step)


def fmt_inr(val: float) -> str:
    if val >= 1000:
        return f"₹{val:,.0f}"
    return f"₹{val:,.1f}" if val % 1 else f"₹{int(val)}"


def compute_rsi(close: pd.Series, period: int = 14) -> float:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    val = rsi.iloc[-1]
    return float(val) if pd.notna(val) else 50.0


def compute_atr(df: pd.DataFrame, period: int = 14) -> float:
    hl = df["High"] - df["Low"]
    hc = (df["High"] - df["Close"].shift()).abs()
    lc = (df["Low"] - df["Close"].shift()).abs()
    tr = pd.concat([hl, hc, lc], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / period, adjust=False).mean().iloc[-1]
    return float(atr) if pd.notna(atr) else float(df["Close"].iloc[-1] * 0.02)


def compute_adx_di(df: pd.DataFrame, period: int = 14):
    high, low, close = df["High"], df["Low"], df["Close"]
    up_move = high.diff()
    down_move = -low.diff()
    plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)

    tr = pd.concat([
        high - low,
        (high - close.shift()).abs(),
        (low - close.shift()).abs(),
    ], axis=1).max(axis=1)

    atr_s = tr.ewm(alpha=1 / period, adjust=False).mean().replace(0, np.nan)
    plus_di = 100.0 * pd.Series(plus_dm, index=df.index).ewm(alpha=1 / period, adjust=False).mean() / atr_s
    minus_di = 100.0 * pd.Series(minus_dm, index=df.index).ewm(alpha=1 / period, adjust=False).mean() / atr_s
    dx = 100.0 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    adx = dx.ewm(alpha=1 / period, adjust=False).mean()

    a = float(adx.iloc[-1]) if pd.notna(adx.iloc[-1]) else 20.0
    p = float(plus_di.iloc[-1]) if pd.notna(plus_di.iloc[-1]) else 20.0
    m = float(minus_di.iloc[-1]) if pd.notna(minus_di.iloc[-1]) else 20.0
    return round(a, 1), round(p, 1), round(m, 1)


def fetch_nse_ban_list() -> set:
    url = "https://nsearchives.nseindia.com/content/fo/fo_secban.csv"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            text = resp.read().decode("utf-8", errors="ignore")
        banned = set()
        for line in text.splitlines()[1:]:
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 2 and parts[1].isalpha():
                banned.add(parts[1].upper())
        return banned
    except Exception:
        return set()


def analyze_option_seller_stock(
    symbol: str,
    name: str,
    sector: str,
    lot_size: int,
    df: pd.DataFrame,
    nifty_ret_20d: float,
    nifty_ret_60d: float,
    banned_set: set,
):
    df = df.dropna(subset=["Open", "High", "Low", "Close", "Volume"]).copy()
    if len(df) < 65:
        return None

    close = df["Close"]
    cmp = float(close.iloc[-1])
    prev_close = float(close.iloc[-2])
    chg_1d = ((cmp - prev_close) / prev_close) * 100.0

    idx_20 = max(0, len(close) - 21)
    idx_60 = max(0, len(close) - 61)
    chg_20d = ((cmp - float(close.iloc[idx_20])) / float(close.iloc[idx_20])) * 100.0
    chg_60d = ((cmp - float(close.iloc[idx_60])) / float(close.iloc[idx_60])) * 100.0

    rs_20d = chg_20d - nifty_ret_20d
    rs_60d = chg_60d - nifty_ret_60d

    ema20_s = close.ewm(span=20, adjust=False).mean()
    ema50_s = close.ewm(span=50, adjust=False).mean()
    ema200_s = close.ewm(span=200, adjust=False).mean()
    ema20 = float(ema20_s.iloc[-1])
    ema50 = float(ema50_s.iloc[-1])
    ema200 = float(ema200_s.iloc[-1])
    ema20_slope = ((ema20 - float(ema20_s.iloc[-6])) / float(ema20_s.iloc[-6])) * 100.0

    rsi = compute_rsi(close, 14)
    atr = compute_atr(df, 14)
    atr_pct = (atr / cmp) * 100.0
    adx, plus_di, minus_di = compute_adx_di(df, 14)

    log_ret = np.log(close / close.shift(1)).dropna()
    hv20_series = log_ret.rolling(20).std() * math.sqrt(252) * 100.0
    hv20 = float(hv20_series.iloc[-1]) if pd.notna(hv20_series.iloc[-1]) else 25.0
    hv_valid = hv20_series.dropna().tail(252)
    hv_rank = float((hv_valid < hv20).mean() * 100.0) if len(hv_valid) >= 20 else 50.0

    gaps = ((df["Open"] - df["Close"].shift(1)).abs() / df["Close"].shift(1)).tail(20).dropna() * 100.0
    max_gap_20d = float(gaps.max()) if len(gaps) else 1.0
    gap_risk = "High" if max_gap_20d >= 4.0 else ("Moderate" if max_gap_20d >= 2.2 else "Low")

    high_52w = float(df["High"].tail(252).max())
    dist_52w_high = ((cmp - high_52w) / high_52w) * 100.0

    avg_vol_20 = float(df["Volume"].tail(20).mean())
    recent_vol = float(df["Volume"].tail(3).mean())
    vol_ratio = (recent_vol / avg_vol_20) if avg_vol_20 > 0 else 1.0

    h20, l20 = float(df["High"].tail(20).max()), float(df["Low"].tail(20).min())
    h60, l60 = float(df["High"].tail(60).max()), float(df["Low"].tail(60).min())
    pivot = (h20 + l20 + cmp) / 3.0

    s1_cands = [v for v in [l20, ema20, ema50, 2 * pivot - h20] if v < cmp * 0.992]
    s1 = max(s1_cands) if s1_cands else cmp - 1.8 * atr
    s1 = min(s1, cmp - 0.9 * atr)
    s2_cands = [v for v in [l60, ema50, ema200, pivot - (h20 - l20)] if v < s1 * 0.985]
    s2 = max(s2_cands) if s2_cands else s1 - 1.8 * atr

    r1_cands = [v for v in [h20, ema20, ema50, 2 * pivot - l20] if v > cmp * 1.008]
    r1 = min(r1_cands) if r1_cands else cmp + 1.8 * atr
    r1 = max(r1, cmp + 0.9 * atr)
    r2_cands = [v for v in [h60, ema50, ema200, pivot + (h20 - l20)] if v > r1 * 1.015]
    r2 = min(r2_cands) if r2_cands else r1 + 1.8 * atr

    s1_dist_pct = ((s1 - cmp) / cmp) * 100.0
    r1_dist_pct = ((r1 - cmp) / cmp) * 100.0

    def ema_pts(price: float, ma: float, max_pts: float, full_pct: float) -> float:
        pct = ((price - ma) / max(1e-6, ma)) * 100.0
        return max(-max_pts, min(max_pts, (pct / full_pct) * max_pts))

    dir_sig = 0.0
    dir_sig += ema_pts(cmp, ema20, 12.0, 2.0)
    dir_sig += ema_pts(cmp, ema50, 14.0, 3.5)
    dir_sig += ema_pts(cmp, ema200, 12.0, 6.0)
    if ema20 > ema50 * 1.006 and ema50 > ema200 * 1.006:
        dir_sig += 10.0
    elif ema20 < ema50 * 0.994 and ema50 < ema200 * 0.994:
        dir_sig -= 10.0
    dir_sig += max(-8.0, min(8.0, ema20_slope * 3.0))

    di_spread = plus_di - minus_di
    adx_weight = max(0.25, min(1.0, (adx - 10.0) / 22.0))
    dir_sig += max(-16.0, min(16.0, (di_spread / 18.0) * 16.0 * adx_weight))
    dir_sig += max(-12.0, min(12.0, rs_20d * 1.4))
    dir_sig += max(-6.0, min(6.0, rs_60d * 0.4))
    dir_sig += max(-10.0, min(10.0, (rsi - 50.0) * 0.45))
    if dist_52w_high >= -5.0:
        dir_sig += 6
    elif dist_52w_high <= -22.0:
        dir_sig -= 6

    signed_tech_score = int(max(-98, min(98, round(dir_sig))))

    seller_edge = 55.0
    if 20 <= adx <= 45: seller_edge += 16
    elif adx > 45: seller_edge += 8
    else: seller_edge -= 8

    if 35 <= hv_rank <= 82: seller_edge += 14
    elif 20 <= hv_rank < 35: seller_edge += 6
    elif hv_rank > 88: seller_edge -= 6

    if atr_pct <= 2.4: seller_edge += 10
    elif atr_pct <= 3.3: seller_edge += 4
    else: seller_edge -= 14

    if gap_risk == "Low": seller_edge += 8
    elif gap_risk == "High": seller_edge -= 12

    dist_ema20_pct = ((cmp - ema20) / ema20) * 100.0
    exhaustion_flag = False
    if signed_tech_score > 0 and (rsi > 78 or dist_ema20_pct > 11.0):
        seller_edge -= 14
        exhaustion_flag = True
    elif signed_tech_score < 0 and (rsi < 24 or dist_ema20_pct < -11.0):
        seller_edge -= 14
        exhaustion_flag = True

    in_ban = symbol in banned_set
    if in_ban:
        seller_edge -= 35

    seller_edge = max(15, min(98, int(round(seller_edge))))

    if signed_tech_score >= 0:
        sr_score = 52.0
        if cmp > pivot: sr_score += 12
        if abs(s1_dist_pct) <= 6.0: sr_score += 12
        if s1 >= ema50 * 0.98: sr_score += 12
        if dist_52w_high >= -6.0: sr_score += 10
    else:
        sr_score = 52.0
        if cmp < pivot: sr_score += 12
        if abs(r1_dist_pct) <= 6.0: sr_score += 12
        if r1 <= ema50 * 1.02: sr_score += 12
        if dist_52w_high <= -15.0: sr_score += 10
    sr_score = max(20, min(98, int(round(sr_score))))

    # 90-day ISO-dated OHLCV candles for TradingView Lightweight Charts v5
    tail90 = df.tail(90)
    chart_data = []
    seen_dates = set()
    for idx, row in tail90.iterrows():
        iso_d = idx.strftime("%Y-%m-%d") if hasattr(idx, "strftime") else str(idx)[:10]
        if iso_d in seen_dates:
            continue
        seen_dates.add(iso_d)
        chart_data.append({
            "time": iso_d,
            "d": idx.strftime("%d %b") if hasattr(idx, "strftime") else iso_d,
            "o": round(float(row["Open"]), 2),
            "h": round(float(row["High"]), 2),
            "l": round(float(row["Low"]), 2),
            "c": round(float(row["Close"]), 2),
            "dma20": round(float(ema20_s.loc[idx]), 2),
            "dma50": round(float(ema50_s.loc[idx]), 2),
        })

    return {
        "symbol": symbol, "name": name, "sector": sector, "lot_size": lot_size,
        "cmp": round(cmp, 2), "chg_1d": round(chg_1d, 2),
        "chg_20d": round(chg_20d, 2), "chg_60d": round(chg_60d, 2),
        "rs_20d": round(rs_20d, 2), "rs_60d": round(rs_60d, 2),
        "rsi": round(rsi, 1), "adx": adx, "plus_di": plus_di, "minus_di": minus_di,
        "dma20": round(ema20, 2), "dma50": round(ema50, 2), "dma200": round(ema200, 2),
        "atr": round(atr, 2), "atr_pct": round(atr_pct, 2),
        "hv20": round(hv20, 1), "hv_rank": round(hv_rank, 0),
        "gap_risk": gap_risk, "max_gap_20d": round(max_gap_20d, 2),
        "exhaustion_flag": exhaustion_flag, "in_ban": in_ban,
        "dist_52w_high": round(dist_52w_high, 2), "vol_ratio": round(vol_ratio, 2),
        "signed_tech_score": signed_tech_score,
        "seller_edge": seller_edge,
        "sr_score": sr_score,
        "sr": {
            "s2": round(s2, 2), "s1": round(s1, 2), "pivot": round(pivot, 2),
            "r1": round(r1, 2), "r2": round(r2, 2),
            "s1_dist_pct": round(s1_dist_pct, 2), "r1_dist_pct": round(r1_dist_pct, 2),
        },
        "chart_data": chart_data,
    }


def fetch_stock_news(symbol: str, company_name: str, bias: str) -> dict:
    headlines = []
    query = urllib.parse.quote(f'"{company_name}" OR "{symbol}" NSE stock')
    rss_url = f"https://news.google.com/rss/search?q={query}&hl=en-IN&gl=IN&ceid=IN:en"

    try:
        req = urllib.request.Request(rss_url, headers={"User-Agent": "Mozilla/5.0 (compatible; NSEFnOScanner/7.0)"})
        with urllib.request.urlopen(req, timeout=7) as resp:
            xml_bytes = resp.read()
        root = ET.fromstring(xml_bytes)
        for item in root.findall(".//item")[:5]:
            t_el = item.find("title")
            l_el = item.find("link")
            s_el = item.find("source")
            if t_el is not None and t_el.text:
                raw_t = t_el.text.strip()
                src = s_el.text.strip() if (s_el is not None and s_el.text) else "Google News"
                if " - " in raw_t and src == "Google News":
                    parts = raw_t.rsplit(" - ", 1)
                    raw_t, src = parts[0], parts[1]
                headlines.append({"title": raw_t, "source": src, "url": l_el.text.strip() if l_el is not None and l_el.text else ""})
    except Exception:
        pass

    if not headlines:
        try:
            yf_news = yf.Ticker(f"{symbol}.NS").news or []
            for n in yf_news[:3]:
                content = n.get("content", n)
                title = content.get("title") or n.get("title")
                pub = (content.get("provider") or {}).get("displayName") or n.get("publisher") or "Yahoo Finance"
                link = ((content.get("canonicalUrl") or {}).get("url")) or n.get("link") or ""
                if title:
                    headlines.append({"title": title, "source": pub, "url": link})
        except Exception:
            pass

    polarity = 0.0
    event_flags = []
    annotated = []
    for h in headlines[:3]:
        low = h["title"].lower()
        sc = 0.0
        for kw, w in POSITIVE_KEYWORDS.items():
            if kw in low: sc += w
        for kw, w in NEGATIVE_KEYWORDS.items():
            if kw in low: sc += w
        for ek, label in EVENT_SHOCK_KW.items():
            if ek in low and label not in event_flags:
                event_flags.append(label)
        polarity += sc
        tag = "Positive" if sc > 0.5 else ("Negative" if sc < -0.5 else "Neutral")
        annotated.append({"title": h["title"], "source": h["source"], "sentiment": tag, "url": h["url"]})

    aligned = polarity if bias == "bullish" else (-polarity if bias == "bearish" else 0.0)
    news_score = int(max(30, min(96, round(68 + aligned * 4.5))))
    if not annotated:
        summary = f"Clean corporate tape with no shock headlines; institutional trend drives {symbol}."
    else:
        summary = f"{'Confirming' if news_score >= 76 else 'Latest'} news flow: \"{annotated[0]['title']}\""
    return {
        "news_score": news_score,
        "news_polarity": round(polarity, 2),
        "event_shock": len(event_flags) > 0,
        "event_shield": event_flags[:2],
        "news_summary": summary,
        "headlines": annotated,
    }


def build_safe_expiry_strikes(m: dict, bias: str, dte: int, event_shock: bool = False) -> dict:
    cmp = m["cmp"]
    step = strike_step(cmp)
    sr = m["sr"]
    sigma = max(0.14, min(0.65, m["hv20"] / 100.0))
    t_yr = max(2, dte) / 365.0
    exp_move_1sd = cmp * sigma * math.sqrt(t_yr)
    safety_mult = 1.15 if event_shock else 0.92

    if bias == "bullish":
        anchor = min(sr["s1"], cmp - exp_move_1sd * safety_mult)
        short_k = round_to_step(anchor, step, "down")
        if short_k >= cmp:
            short_k = round_to_step(cmp - step, step, "down")
        width = max(step * 2, round_to_step(cmp * (0.025 if dte <= 15 else 0.038), step, "nearest"))
        hedge_k = max(step, short_k - width)
        z_low = round_to_step(short_k - step, step, "down")
        z_high = round_to_step(min(cmp - step * 0.5, sr["s1"]), step, "nearest")
        if z_high <= z_low: z_high = short_k
        z_score = math.log(cmp / max(1.0, short_k)) / max(0.01, sigma * math.sqrt(t_yr))
        pop = int(round(max(55, min(92, norm_cdf(z_score) * 100.0))))
        cushion = round(((cmp - short_k) / cmp) * 100.0, 1)
        return {
            "zone": f"{fmt_inr(z_low)} – {fmt_inr(z_high)}",
            "invalidation": round(z_low * 0.99, 1),
            "short_strike": short_k,
            "hedge_strike": hedge_k,
            "pop_pct": pop,
            "cushion_pct": cushion,
        }
    elif bias == "bearish":
        anchor = max(sr["r1"], cmp + exp_move_1sd * safety_mult)
        short_k = round_to_step(anchor, step, "up")
        if short_k <= cmp:
            short_k = round_to_step(cmp + step, step, "up")
        width = max(step * 2, round_to_step(cmp * (0.025 if dte <= 15 else 0.038), step, "nearest"))
        hedge_k = short_k + width
        z_low = round_to_step(max(cmp + step * 0.5, sr["r1"]), step, "nearest")
        z_high = round_to_step(short_k + step, step, "up")
        if z_high <= z_low: z_high = short_k + step
        z_score = math.log(short_k / max(1.0, cmp)) / max(0.01, sigma * math.sqrt(t_yr))
        pop = int(round(max(55, min(92, norm_cdf(z_score) * 100.0))))
        cushion = round(((short_k - cmp) / cmp) * 100.0, 1)
        return {
            "zone": f"{fmt_inr(z_low)} – {fmt_inr(z_high)}",
            "invalidation": round(z_high * 1.01, 1),
            "short_strike": short_k,
            "hedge_strike": hedge_k,
            "pop_pct": pop,
            "cushion_pct": cushion,
        }
    else:
        put_k = round_to_step(min(sr["s1"], cmp - exp_move_1sd * 0.9), step, "down")
        call_k = round_to_step(max(sr["r1"], cmp + exp_move_1sd * 0.9), step, "up")
        return {
            "zone": f"{fmt_inr(put_k)} – {fmt_inr(call_k)} Range",
            "invalidation": round(cmp, 1),
            "short_strike": put_k,
            "hedge_strike": call_k,
            "pop_pct": 68,
            "cushion_pct": round(abs(cmp - put_k) / cmp * 100.0, 1),
        }


def build_stock_entry(m: dict, news_info: dict, expiry_meta: dict, include_chart: bool = True) -> dict:
    news_adj = max(-14, min(14, int(round(news_info["news_polarity"] * 2.2))))
    signed_score = int(max(-98, min(98, m["signed_tech_score"] + news_adj)))
    verdict_label, verdict_code, bias = classify_5_tier(signed_score)

    trend_mag = min(98, int(round(40 + abs(signed_score) * 0.60)))
    seller_rating = int(round(
        0.30 * trend_mag +
        0.25 * m["seller_edge"] +
        0.25 * m["sr_score"] +
        0.20 * news_info["news_score"]
    ))
    seller_rating = max(25, min(97, seller_rating))

    curr_lvl = build_safe_expiry_strikes(m, bias, expiry_meta["current_month"]["dte"], news_info["event_shock"])
    next_lvl = build_safe_expiry_strikes(m, bias, expiry_meta["next_month"]["dte"], news_info["event_shock"])
    rec_key = expiry_meta["recommended"]
    rec_lvl = next_lvl if rec_key == "next" else curr_lvl
    rec_mon = (expiry_meta["next_month"]["label"] if rec_key == "next" else expiry_meta["current_month"]["label"]).split()[0]

    sr = dict(m["sr"])
    if bias == "bullish":
        sr["structure"] = "Institutional Uptrend Above EMA 20/50/200 & Nifty RS Leader"
        strategy = "1-Sigma Put Support Study (Bull Put Spread)"
        opt_action = f"{rec_mon} {rec_lvl['short_strike']} PE Support / {rec_lvl['hedge_strike']} PE Hedge (~{rec_lvl['pop_pct']}% Model PoP)"
        conclusion = (
            f"{verdict_label.upper()} (Quant Score {seller_rating}/100) — {opt_action}. "
            f"1-Sigma floor sits {rec_lvl['cushion_pct']}% below CMP under S1 ({fmt_inr(sr['s1'])}), "
            f"with ADX {m['adx']}, Nifty RS {m['rs_20d']:+.1f}%, and {m['gap_risk']} gap risk."
        )
    elif bias == "bearish":
        sr["structure"] = "Sustained Downtrend Below EMA Supply Wall & Nifty RS Laggard"
        strategy = "1-Sigma Call Resistance Study (Bear Call Spread)"
        opt_action = f"{rec_mon} {rec_lvl['short_strike']} CE Cap / {rec_lvl['hedge_strike']} CE Hedge (~{rec_lvl['pop_pct']}% Model PoP)"
        conclusion = (
            f"{verdict_label.upper()} (Quant Score {seller_rating}/100) — {opt_action}. "
            f"1-Sigma ceiling sits {rec_lvl['cushion_pct']}% above CMP over R1 ({fmt_inr(sr['r1'])}), "
            f"with ADX {m['adx']}, Nifty RS {m['rs_20d']:+.1f}%, and {m['gap_risk']} gap risk."
        )
    else:
        sr["structure"] = "Range-Bound / Consolidating Between S1 & R1"
        strategy = "Range-Bound Neutral Study (Iron Condor)"
        opt_action = f"Neutral Range: {rec_lvl['short_strike']} PE – {rec_lvl['hedge_strike']} CE"
        conclusion = (
            f"NEUTRAL (Signal {signed_score:+d}) — Sideways tape between S1 ({fmt_inr(sr['s1'])}) and R1 ({fmt_inr(sr['r1'])}). "
            f"No directional trend edge detected."
        )

    shield = list(news_info.get("event_shield", []))
    if m["in_ban"]:
        shield.insert(0, "NSE F&O Ban")
    if m["exhaustion_flag"]:
        shield.append("RSI Exhaustion")
    if m["gap_risk"] == "High":
        shield.append("High Gap Risk")

    entry = {
        "symbol": m["symbol"], "name": m["name"], "sector": m["sector"],
        "bias": bias, "verdict": verdict_label, "verdict_code": verdict_code,
        "signed_score": signed_score, "rating": seller_rating,
        "strategy": strategy, "opt_action": opt_action,
        "cmp": m["cmp"], "chg_1d": m["chg_1d"], "chg_20d": m["chg_20d"],
        "rs_20d": m["rs_20d"], "rsi": m["rsi"], "adx": m["adx"],
        "dma20": m["dma20"], "dma50": m["dma50"], "dma200": m["dma200"],
        "atr_pct": m["atr_pct"], "hv20": m["hv20"], "hv_rank": int(m["hv_rank"]),
        "gap_risk": m["gap_risk"], "in_ban": m["in_ban"],
        "exhaustion_flag": m["exhaustion_flag"],
        "event_shield": shield,
        "dist_52w_high": m["dist_52w_high"], "vol_ratio": m["vol_ratio"],
        "scores": {
            "trend": trend_mag, "seller_edge": m["seller_edge"],
            "sr": m["sr_score"], "news": news_info["news_score"],
            "composite": seller_rating,
        },
        "sr": sr,
        "expiries": {"current": curr_lvl, "next": next_lvl},
        "lot_size": m["lot_size"],
        "reasons": {
            "technical": (
                f"CMP {fmt_inr(m['cmp'])} ({m['chg_1d']:+.2f}% 1D, {m['chg_20d']:+.1f}% 20D) | "
                f"Nifty RS: {m['rs_20d']:+.1f}% | ADX: {m['adx']} (+DI {m['plus_di']} / -DI {m['minus_di']}) | RSI: {m['rsi']}."
            ),
            "seller_edge": (
                f"HV(20D) {m['hv20']}% (IV Rank Proxy {int(m['hv_rank'])}%) · Daily ATR {m['atr_pct']}% · "
                f"20D Max Gap {m['max_gap_20d']}% ({m['gap_risk']} Gap Risk)."
            ),
            "sr_analysis": f"S2 {fmt_inr(sr['s2'])} · S1 {fmt_inr(sr['s1'])} ({sr['s1_dist_pct']:+.1f}%) · Pivot {fmt_inr(sr['pivot'])} · R1 {fmt_inr(sr['r1'])} ({sr['r1_dist_pct']:+.1f}%) · R2 {fmt_inr(sr['r2'])}.",
            "news": news_info["news_summary"],
            "risk": f"Technical invalidation level: daily close beyond {fmt_inr(rec_lvl['invalidation'])}. Reference hedge strike: {rec_lvl['hedge_strike']}.",
        },
        "conclusion": conclusion,
        "headlines": news_info["headlines"],
    }
    if include_chart:
        entry["chart_data"] = m["chart_data"]
    return entry


# ==============================================================================
# MCX COMMODITY ENGINE (GOLDM, SILVERM, CRUDEOILM)
# ==============================================================================

COMMODITY_CONFIGS = [
    {
        "symbol": "GOLDM", "name": "MCX Gold Mini", "sector": "Precious Metals (MCX)",
        "yf_ticker": "GC=F", "unit_label": "₹ / 10g", "lot_desc": "100g (₹10 per ₹1)",
        "lot_size": 10, "strike_step": 1000,
        "settlement": "Physical Delivery (Exit before expiry)",
        "news_query": '"MCX gold" OR "gold price" Fed dollar yields India',
        "inr_factor": (10.0 / 31.1034768) * 1.153, "global_unit": "$/oz",
    },
    {
        "symbol": "SILVERM", "name": "MCX Silver Mini", "sector": "Precious Metals (MCX)",
        "yf_ticker": "SI=F", "unit_label": "₹ / kg", "lot_desc": "5 kg (₹5 per ₹1)",
        "lot_size": 5, "strike_step": 2500,
        "settlement": "Physical Delivery (Exit before expiry)",
        "news_query": '"MCX silver" OR "silver price" COMEX Fed industrial',
        "inr_factor": 32.1507466 * 1.19, "global_unit": "$/oz",
    },
    {
        "symbol": "CRUDEOILM", "name": "MCX Crude Oil Mini", "sector": "Energy (MCX)",
        "yf_ticker": "CL=F", "unit_label": "₹ / barrel", "lot_desc": "10 Barrels (₹10 per ₹1)",
        "lot_size": 10, "strike_step": 100,
        "settlement": "Cash Settled",
        "news_query": '"crude oil price" OR "MCX crude" OPEC EIA inventory WTI',
        "inr_factor": 1.005, "global_unit": "$/bbl",
    },
]

COMMODITY_BULL_KW = {
    "reclaims": 2.0, "safe-haven": 2.4, "safe haven": 2.4, "rate cut": 2.8,
    "dovish": 2.5, "supply cut": 2.8, "opec cut": 3.0, "inventory draw": 2.6,
    "geopolitical": 1.8, "war": 1.8, "weak dollar": 2.2, "surge": 2.2, "rally": 2.0, "higher": 1.4,
}
COMMODITY_BEAR_KW = {
    "inventory build": -2.8, "inventories jump": -2.8, "strong supply": -2.6, "surplus": -2.6,
    "rate hike": -2.8, "tightening": -2.6, "hawkish": -2.5, "elevated yields": -2.2,
    "strong dollar": -2.2, "liquidation": -2.6, "sell-off": -2.4, "crash": -2.8,
    "slipped": -1.8, "ceasefire": -2.2, "de-escalation": -2.2, "drops": -2.0, "falls": -2.0,
}


def prev_business_day(d: date, days_back: int) -> date:
    cur, rem = d, days_back
    while rem > 0:
        cur -= timedelta(days=1)
        if cur.weekday() < 5 and cur not in NSE_HOLIDAYS:
            rem -= 1
    return cur


def get_mcx_expiry_pair(symbol: str, today: date) -> dict:
    def nth_day(y: int, m: int, dn: int) -> date:
        d = date(y, m, min(dn, calendar.monthrange(y, m)[1]))
        while d.weekday() >= 5 or d in NSE_HOLIDAYS:
            d -= timedelta(days=1)
        return d

    def adv(y: int, m: int, s: int = 1):
        m2 = m + s
        while m2 > 12:
            m2 -= 12
            y += 1
        return y, m2

    expiries = []
    y, m = today.year, today.month
    for off in range(0, 6):
        yy, mm = adv(y, m, off)
        if symbol == "CRUDEOILM":
            fut_d = nth_day(yy, mm, 19)
            opt_d = prev_business_day(fut_d, 2)
        elif symbol == "GOLDM":
            fy, fm = adv(yy, mm, 1)
            fut_d = nth_day(fy, fm, 5)
            opt_d = prev_business_day(fut_d, 5)
        else:
            opt_d = prev_business_day(nth_day(yy, mm, 31), 3)
            fy, fm = yy, mm
            while fm not in [2, 4, 6, 8, 11] or nth_day(fy, fm, 31) < opt_d:
                fy, fm = adv(fy, fm, 1)
            fut_d = nth_day(fy, fm, 31)
        if opt_d >= today:
            expiries.append((opt_d, fut_d))
        if len(expiries) >= 2:
            break

    (c_opt, c_fut), (n_opt, n_fut) = expiries[0], expiries[1]
    c_dte, n_dte = max(0, (c_opt - today).days), max(1, (n_opt - today).days)
    if n_dte <= 45 or c_dte <= 5:
        rec = "next"
        note = f"Next option ({n_opt.strftime('%d %b %Y')}) is {n_dte} DTE (≤ 45d) — Next Expiry is Primary."
    else:
        rec = "current"
        note = f"Next option ({n_opt.strftime('%d %b %Y')}) is {n_dte} DTE (> 45d) — Active {c_opt.strftime('%b %Y')} Option ({c_dte} DTE) is Primary."
    return {
        "current": {"label": c_opt.strftime("%d %b %Y Opt"), "fut": c_fut.strftime("%d %b %Y Fut"), "dte": c_dte},
        "next": {"label": n_opt.strftime("%d %b %Y Opt"), "fut": n_fut.strftime("%d %b %Y Fut"), "dte": n_dte},
        "recommended": rec, "rule_note": note,
    }


def fetch_commodity_news(cfg: dict) -> dict:
    headlines = []
    q = urllib.parse.quote(cfg["news_query"])
    rss_url = f"https://news.google.com/rss/search?q={q}&hl=en-IN&gl=IN&ceid=IN:en"
    try:
        req = urllib.request.Request(rss_url, headers={"User-Agent": "Mozilla/5.0 (compatible; MCXScanner/7.0)"})
        with urllib.request.urlopen(req, timeout=7) as resp:
            root = ET.fromstring(resp.read())
        for item in root.findall(".//item")[:4]:
            t_el, l_el, s_el = item.find("title"), item.find("link"), item.find("source")
            if t_el is not None and t_el.text:
                raw_t = t_el.text.strip()
                src = s_el.text.strip() if (s_el is not None and s_el.text) else "Global Wire"
                if " - " in raw_t and src == "Global Wire":
                    parts = raw_t.rsplit(" - ", 1)
                    raw_t, src = parts[0], parts[1]
                headlines.append({"title": raw_t, "source": src, "url": l_el.text.strip() if l_el is not None and l_el.text else ""})
    except Exception:
        pass

    pol = 0.0
    event_flags = []
    ann = []
    for h in headlines[:3]:
        low = h["title"].lower()
        sc = sum(w for kw, w in COMMODITY_BULL_KW.items() if kw in low) + sum(w for kw, w in COMMODITY_BEAR_KW.items() if kw in low)
        for rk, lbl in EVENT_SHOCK_KW.items():
            if rk in low and lbl not in event_flags:
                event_flags.append(lbl)
        pol += sc
        ann.append({"title": h["title"], "source": h["source"], "sentiment": "Positive" if sc > 0.5 else ("Negative" if sc < -0.5 else "Neutral"), "url": h["url"]})
    return {"polarity": pol, "event_risk": len(event_flags) > 0, "event_shield": event_flags[:2], "headlines": ann}


def scan_commodities(today: date) -> list:
    yf_tickers = [c["yf_ticker"] for c in COMMODITY_CONFIGS] + ["INR=X", "DX-Y.NYB"]
    raw = yf.download(tickers=yf_tickers, period="1y", interval="1d", group_by="ticker", auto_adjust=True, threads=True, progress=False)

    def get_df(tkr):
        if isinstance(raw.columns, pd.MultiIndex) and tkr in raw.columns.get_level_values(0):
            return raw[tkr].dropna(subset=["Close"])
        return pd.DataFrame()

    fx_df = get_df("INR=X")
    usdinr = float(fx_df["Close"].iloc[-1]) if len(fx_df) else 92.86
    dxy_df = get_df("DX-Y.NYB")
    dxy_val = float(dxy_df["Close"].iloc[-1]) if len(dxy_df) else 104.2

    results = []
    for cfg in COMMODITY_CONFIGS:
        gdf = get_df(cfg["yf_ticker"])
        if len(gdf) < 65:
            continue
        df_inr = gdf.copy()
        scale = usdinr * cfg["inr_factor"]
        for col in ["Open", "High", "Low", "Close"]:
            df_inr[col] = df_inr[col] * scale
        if "Volume" not in df_inr.columns or df_inr["Volume"].sum() == 0:
            df_inr["Volume"] = 10000.0

        m = analyze_option_seller_stock(cfg["symbol"], cfg["name"], cfg["sector"], cfg["lot_size"], df_inr, 0.0, 0.0, set())
        if not m:
            continue
        g_last = float(gdf["Close"].iloc[-1])
        g_20d = ((g_last - float(gdf["Close"].iloc[-21])) / float(gdf["Close"].iloc[-21])) * 100.0
        n_raw = fetch_commodity_news(cfg)
        signed = int(max(-98, min(98, m["signed_tech_score"] + max(-18, min(18, int(round(n_raw["polarity"] * 2.5)))))))
        verdict_label, verdict_code, bias = classify_5_tier(signed)
        news_s = int(max(35, min(95, round(68 + (n_raw["polarity"] if bias == "bullish" else -n_raw["polarity"]) * 4.0))))
        rating = int(round(0.30 * min(98, 40 + abs(signed) * 0.6) + 0.25 * m["seller_edge"] + 0.25 * m["sr_score"] + 0.20 * news_s))

        exp_meta = get_mcx_expiry_pair(cfg["symbol"], today)
        step = cfg["strike_step"]
        sr = dict(m["sr"])
        sigma = max(0.15, min(0.55, m["hv20"] / 100.0))

        def mcx_strike(dte: int):
            cmp_v = m["cmp"]
            em = cmp_v * sigma * math.sqrt(max(3, dte) / 365.0)
            mult = 1.25 if n_raw["event_risk"] else 1.0
            width = max(step * 2, round_to_step(cmp_v * 0.03, step, "nearest"))
            if bias == "bullish":
                sk = round_to_step(min(sr["s1"], cmp_v - em * mult), step, "down")
                hk = max(step, sk - width)
                pop = int(round(max(60, min(92, norm_cdf(math.log(cmp_v / max(1, sk)) / max(0.01, sigma * math.sqrt(max(3, dte) / 365.0))) * 100))))
                return {"zone": f"{fmt_inr(sk - step)} – {fmt_inr(sk + step)}", "invalidation": round((sk - step) * 0.99, 1), "short_strike": sk, "hedge_strike": hk, "pop_pct": pop, "cushion_pct": round((cmp_v - sk) / cmp_v * 100, 1)}
            elif bias == "bearish":
                sk = round_to_step(max(sr["r1"], cmp_v + em * mult), step, "up")
                hk = sk + width
                pop = int(round(max(60, min(92, norm_cdf(math.log(sk / max(1, cmp_v)) / max(0.01, sigma * math.sqrt(max(3, dte) / 365.0))) * 100))))
                return {"zone": f"{fmt_inr(sk - step)} – {fmt_inr(sk + step)}", "invalidation": round((sk + step) * 1.01, 1), "short_strike": sk, "hedge_strike": hk, "pop_pct": pop, "cushion_pct": round((sk - cmp_v) / cmp_v * 100, 1)}
            else:
                pk = round_to_step(min(sr["s1"], cmp_v - em), step, "down")
                ck = round_to_step(max(sr["r1"], cmp_v + em), step, "up")
                return {"zone": f"{fmt_inr(pk)} – {fmt_inr(ck)} Range", "invalidation": round(cmp_v, 1), "short_strike": pk, "hedge_strike": ck, "pop_pct": 68, "cushion_pct": round(abs(cmp_v - pk) / cmp_v * 100, 1)}

        c_lvl, n_lvl = mcx_strike(exp_meta["current"]["dte"]), mcx_strike(exp_meta["next"]["dte"])
        rec_k = exp_meta["recommended"]
        rec_lvl = n_lvl if rec_k == "next" else c_lvl
        opt_t = "PE" if bias == "bullish" else ("CE" if bias == "bearish" else "STRANGLE")
        top_hl = n_raw["headlines"][0]["title"] if n_raw["headlines"] else f"Global {cfg['symbol']} tracking COMEX/WTI & USD/INR."

        results.append({
            "symbol": cfg["symbol"], "name": cfg["name"], "asset_class": "commodity",
            "sector": cfg["sector"], "unit_label": cfg["unit_label"],
            "lot_desc": cfg["lot_desc"], "lot_size": cfg["lot_size"],
            "settlement": cfg["settlement"], "bias": bias,
            "verdict": verdict_label, "verdict_code": verdict_code,
            "signed_score": signed, "rating": rating,
            "strategy": "1-Sigma Put Support Study" if bias == "bullish" else ("1-Sigma Call Resistance Study" if bias == "bearish" else "Range-Bound Neutral Study"),
            "opt_action": (
                f"{exp_meta[rec_k]['label']} {rec_lvl['short_strike']} {opt_t} Level / {rec_lvl['hedge_strike']} {opt_t} Hedge (~{rec_lvl['pop_pct']}% Model PoP)"
                if bias != "neutral" else f"Neutral Range: {rec_lvl['short_strike']} PE – {rec_lvl['hedge_strike']} CE"
            ),
            "cmp": m["cmp"], "chg_1d": m["chg_1d"], "chg_20d": m["chg_20d"],
            "rs_20d": 0.0, "rsi": m["rsi"], "adx": m["adx"],
            "dma20": m["dma20"], "dma50": m["dma50"], "dma200": m["dma200"],
            "atr_pct": m["atr_pct"], "hv20": m["hv20"], "hv_rank": int(m["hv_rank"]),
            "gap_risk": m["gap_risk"], "in_ban": False, "exhaustion_flag": m["exhaustion_flag"],
            "event_shield": n_raw["event_shield"],
            "dist_52w_high": m["dist_52w_high"], "vol_ratio": m["vol_ratio"],
            "global_ref": {
                "benchmark": f"{cfg['yf_ticker']}: {g_last:,.2f} {cfg['global_unit']} ({g_20d:+.1f}% 20D)",
                "usdinr": round(usdinr, 2),
                "dxy_note": f"DXY {dxy_val:.1f} · USD/INR ₹{usdinr:.2f}",
            },
            "scores": {"trend": min(98, int(40 + abs(signed) * 0.6)), "seller_edge": m["seller_edge"], "sr": m["sr_score"], "news": news_s, "composite": rating},
            "sr": sr, "expiry_meta": exp_meta, "expiries": {"current": c_lvl, "next": n_lvl},
            "reasons": {
                "global_trend": f"Global {cfg['yf_ticker']} at {g_last:,.2f} {cfg['global_unit']} ({g_20d:+.1f}% 20D) · DXY {dxy_val:.1f} · USD/INR ₹{usdinr:.2f}.",
                "technical": f"MCX est. {fmt_inr(m['cmp'])} ({m['chg_1d']:+.2f}% 1D, {m['chg_20d']:+.1f}% 20D) | ADX {m['adx']} | RSI {m['rsi']}.",
                "seller_edge": f"HV(20D) {m['hv20']}% (IV Rank {int(m['hv_rank'])}%) · ATR {m['atr_pct']}% · {cfg['settlement']}.",
                "sr_analysis": f"S2 {fmt_inr(sr['s2'])} · S1 {fmt_inr(sr['s1'])} · Pivot {fmt_inr(sr['pivot'])} · R1 {fmt_inr(sr['r1'])} · R2 {fmt_inr(sr['r2'])}.",
                "news": f"Global/MCX catalyst: \"{top_hl}\"",
                "risk": f"{'Macro event buffer applied. ' if n_raw['event_risk'] else ''}{cfg['settlement']}.",
            },
            "conclusion": (
                f"{verdict_label.upper()} (Quant Score {rating}/100) — "
                + (f"{exp_meta[rec_k]['label']} {rec_lvl['short_strike']} {opt_t} 1-Sigma level / {rec_lvl['hedge_strike']} {opt_t} hedge ({rec_lvl['cushion_pct']}% buffer, ~{rec_lvl['pop_pct']}% Model PoP)."
                   if bias != "neutral" else f"Neutral range between {fmt_inr(rec_lvl['short_strike'])} and {fmt_inr(rec_lvl['hedge_strike'])}.")
            ),
            "headlines": n_raw["headlines"],
            "chart_data": m["chart_data"],
        })
    results.sort(key=lambda x: x["rating"], reverse=True)
    return results


def update_scan_history(today_iso: str, updated_at: str, top_bull: list, top_bear: list, all_stocks: dict, rec_key: str):
    """Appends today's scan to history.json and grades prior scans against latest CMP."""
    hist_path = "history.json"
    history = {"updated_at": updated_at, "summary": {}, "sessions": []}
    if os.path.exists(hist_path):
        try:
            with open(hist_path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, dict) and isinstance(loaded.get("sessions"), list):
                    history = loaded
        except Exception:
            pass

    # Grade all existing sessions against latest CMP
    total_graded, held_safe = 0, 0
    for sess in history["sessions"]:
        if sess.get("date") == today_iso:
            continue
        for p in sess.get("picks", []):
            sym = p["symbol"]
            live = all_stocks.get(sym)
            if not live:
                continue
            cur_cmp = live["cmp"]
            p["latest_cmp"] = cur_cmp
            p["move_pct"] = round(((cur_cmp - p["scan_cmp"]) / max(1e-6, p["scan_cmp"])) * 100.0, 2)
            if p["bias"] == "bullish":
                safe = cur_cmp > p["short_strike"]
            else:
                safe = cur_cmp < p["short_strike"]
            p["status"] = "Held Safe" if safe else "Breached"
            total_graded += 1
            if safe:
                held_safe += 1

    # Add or replace today's session entry
    today_picks = []
    for item in (top_bull[:3] + top_bear[:3]):
        lvl = item["expiries"][rec_key]
        today_picks.append({
            "symbol": item["symbol"],
            "bias": item["bias"],
            "verdict": item["verdict"],
            "rating": item["rating"],
            "scan_cmp": item["cmp"],
            "latest_cmp": item["cmp"],
            "move_pct": 0.0,
            "short_strike": lvl["short_strike"],
            "hedge_strike": lvl["hedge_strike"],
            "status": "Active",
        })

    sessions = [s for s in history["sessions"] if s.get("date") != today_iso]
    sessions.insert(0, {
        "date": today_iso,
        "label": updated_at,
        "picks": today_picks,
    })
    sessions = sessions[:15]  # Keep last 15 trading sessions compact

    hit_rate = round((held_safe / total_graded) * 100.0, 1) if total_graded > 0 else 100.0
    out = {
        "updated_at": updated_at,
        "summary": {
            "sessions_tracked": len(sessions),
            "graded_picks": total_graded,
            "held_safe": held_safe,
            "safety_rate_pct": hit_rate,
        },
        "sessions": sessions,
    }
    with open(hist_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    return out


def run_scan() -> dict:
    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist)
    expiry_meta = compute_expiry_schedule(now_ist.date())
    banned_set = fetch_nse_ban_list()

    tickers = [f"{sym}.NS" for sym, _, _, _ in FNO_UNIVERSE] + ["^NSEI", "^INDIAVIX"]
    print(f"Downloading 1y OHLCV for {len(FNO_UNIVERSE)} NSE F&O stocks + Nifty 50 + India VIX...")
    raw = yf.download(tickers=tickers, period="1y", interval="1d", group_by="ticker", auto_adjust=True, threads=True, progress=False)

    nifty_cmp, nifty_1d, nifty_ret_20d, nifty_ret_60d = 25280.0, 0.0, 0.0, 0.0
    vix_cmp, vix_1d = 14.2, 0.0
    try:
        ndf = raw["^NSEI"].dropna(subset=["Close"]) if isinstance(raw.columns, pd.MultiIndex) else pd.DataFrame()
        if len(ndf) >= 61:
            nc = ndf["Close"]
            nifty_cmp = round(float(nc.iloc[-1]), 2)
            nifty_1d = round(float(((nc.iloc[-1] - nc.iloc[-2]) / nc.iloc[-2]) * 100.0), 2)
            nifty_ret_20d = float(((nc.iloc[-1] - nc.iloc[-21]) / nc.iloc[-21]) * 100.0)
            nifty_ret_60d = float(((nc.iloc[-1] - nc.iloc[-61]) / nc.iloc[-61]) * 100.0)
    except Exception:
        pass
    try:
        vdf = raw["^INDIAVIX"].dropna(subset=["Close"]) if isinstance(raw.columns, pd.MultiIndex) else pd.DataFrame()
        if len(vdf) >= 2:
            vc = vdf["Close"]
            vix_cmp = round(float(vc.iloc[-1]), 2)
            vix_1d = round(float(((vc.iloc[-1] - vc.iloc[-2]) / vc.iloc[-2]) * 100.0), 2)
    except Exception:
        pass

    metrics = []
    for sym, name, sector, lot_size in FNO_UNIVERSE:
        tkr = f"{sym}.NS"
        try:
            df = raw[tkr] if isinstance(raw.columns, pd.MultiIndex) else raw
            res = analyze_option_seller_stock(sym, name, sector, lot_size, df, nifty_ret_20d, nifty_ret_60d, banned_set)
            if res:
                metrics.append(res)
        except Exception as exc:
            print(f"Skipping {sym}: {exc}")

    if len(metrics) < 20:
        raise RuntimeError(f"Only {len(metrics)} valid stocks downloaded; aborting overwrite.")

    bull_cands = [m for m in metrics if m["signed_tech_score"] >= 20 and not m["in_ban"]]
    bear_cands = [m for m in metrics if m["signed_tech_score"] <= -20 and not m["in_ban"]]

    bull_cands.sort(key=lambda x: (0.45 * x["signed_tech_score"] + 0.35 * x["seller_edge"] + 0.20 * x["sr_score"]), reverse=True)
    bear_cands.sort(key=lambda x: (0.45 * abs(x["signed_tech_score"]) + 0.35 * x["seller_edge"] + 0.20 * x["sr_score"]), reverse=True)

    news_cache = {}
    for m in bull_cands[:12]:
        news_cache[m["symbol"]] = fetch_stock_news(m["symbol"], m["name"], "bullish")
    for m in bear_cands[:12]:
        if m["symbol"] not in news_cache:
            news_cache[m["symbol"]] = fetch_stock_news(m["symbol"], m["name"], "bearish")

    all_stocks = {}
    top_bull_full, top_bear_full = [], []
    sector_buckets = {}

    for m in metrics:
        sym = m["symbol"]
        n_info = news_cache.get(sym, {
            "news_score": 68, "news_polarity": 0.0, "event_shock": False, "event_shield": [],
            "news_summary": f"Standard tape coverage; quant score driven by EMA stack, ADX ({m['adx']}), Nifty RS ({m['rs_20d']:+.1f}%), and HV Rank ({int(m['hv_rank'])}%).",
            "headlines": [],
        })
        compact = build_stock_entry(m, n_info, expiry_meta, include_chart=False)
        all_stocks[sym] = compact

        sec = m["sector"]
        sector_buckets.setdefault(sec, []).append(compact)

        if sym in news_cache:
            full_item = build_stock_entry(m, n_info, expiry_meta, include_chart=True)
            if full_item["bias"] == "bullish":
                top_bull_full.append(full_item)
            elif full_item["bias"] == "bearish":
                top_bear_full.append(full_item)

    top_bull_full.sort(key=lambda x: (x["rating"], x["signed_score"]), reverse=True)
    top_bear_full.sort(key=lambda x: (x["rating"], abs(x["signed_score"])), reverse=True)
    top_bull = top_bull_full[:6]
    top_bear = top_bear_full[:6]

    sector_stats = []
    for sec, items in sector_buckets.items():
        avg_sig = round(sum(x["signed_score"] for x in items) / len(items), 1)
        avg_1d = round(sum(x["chg_1d"] for x in items) / len(items), 2)
        sector_stats.append({
            "sector": sec, "count": len(items), "avg_signal": avg_sig, "avg_1d": avg_1d,
            "bull_count": sum(1 for x in items if x["bias"] == "bullish"),
            "bear_count": sum(1 for x in items if x["bias"] == "bearish"),
        })
    sector_stats.sort(key=lambda x: x["avg_signal"], reverse=True)

    commodities = scan_commodities(now_ist.date())
    for c in commodities:
        c_copy = dict(c)
        c_copy.pop("chart_data", None)
        all_stocks[c["symbol"]] = c_copy

    above_50 = sum(1 for x in metrics if x["cmp"] > x["dma50"])
    breadth_pct = round((above_50 / len(metrics)) * 100)
    vix_regime = "Calm" if vix_cmp < 13.5 else ("Elevated" if vix_cmp >= 18.0 else "Normal")

    updated_str = now_ist.strftime("%d %b %Y, %I:%M %p IST")
    update_scan_history(now_ist.date().isoformat(), updated_str, top_bull, top_bear, all_stocks, expiry_meta["recommended"])

    return {
        "updated_at": updated_str,
        "universe_scanned": len(metrics),
        "nifty_20d_ret": round(nifty_ret_20d, 2),
        "breadth_above_50dma": breadth_pct,
        "banned_count": len(banned_set),
        "market_pulse": {
            "nifty_cmp": nifty_cmp,
            "nifty_1d": nifty_1d,
            "nifty_20d": round(nifty_ret_20d, 2),
            "vix_cmp": vix_cmp,
            "vix_1d": vix_1d,
            "vix_regime": vix_regime,
            "breadth_pct": breadth_pct,
            "top_sector": sector_stats[0]["sector"] if sector_stats else "NBFC",
            "top_sector_sig": sector_stats[0]["avg_signal"] if sector_stats else 0,
            "weak_sector": sector_stats[-1]["sector"] if sector_stats else "IT Services",
            "weak_sector_sig": sector_stats[-1]["avg_signal"] if sector_stats else 0,
        },
        "sector_stats": sector_stats,
        "expiry_meta": expiry_meta,
        "market_note": (
            f"Quantitative Scan across {len(metrics)} liquid NSE F&O stocks (Breadth: {breadth_pct}% > 50 EMA; "
            f"Nifty 50: {nifty_cmp:,.2f} [{nifty_1d:+.2f}%]; India VIX: {vix_cmp:.2f}) + MCX Mini Commodities."
        ),
        "bullish": top_bull,
        "bearish": top_bear,
        "commodities": commodities,
        "all_stocks": all_stocks,
    }


if __name__ == "__main__":
    data = run_scan()
    with open("picks.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"Updated picks.json & history.json at {data['updated_at']} | Bull: {len(data['bullish'])} | Bear: {len(data['bearish'])} | All Searchable: {len(data['all_stocks'])}")
