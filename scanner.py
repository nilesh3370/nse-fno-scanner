"""
PulseF&O v8 — Lean Daily NSE F&O Scanner
Generates strictly:
  - picks.json   (Bullish & Bearish stocks with CMP, Key S1/R1, Model POP %, Conviction)
  - history.json (Rolling 30-day forward-tracked directional stock move log)

Usage:
  python scanner.py --mode full     # Morning run: new signals + log session + refresh 30D moves
  python scanner.py --mode update   # Closing run: keep morning signals, refresh CMP & 30D moves
"""

from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yfinance as yf

try:
    from zoneinfo import ZoneInfo
    IST = ZoneInfo("Asia/Kolkata")
except Exception:
    IST = timezone(timedelta(hours=5, minutes=30))

# Output paths in repo root (served directly by GitHub Pages)
PICKS_PATH = Path("picks.json")
HISTORY_PATH = Path("history.json")

# Number of signals displayed on site & logged daily to 30D history
MAX_SIGNALS_PER_SIDE = 12
TOP_HISTORY_PER_SIDE = 4
HISTORY_ROLLING_DAYS = 31
VERSION = "v8"

# Curated liquid NSE F&O universe: (NSE Symbol, Company Name, Sector)
# Uses updated post-2025/2026 NSE tickers (e.g., ETERNAL, TMCV, TMPV)
UNIVERSE: list[tuple[str, str, str]] = [
    ("HDFCBANK", "HDFC Bank", "Banking"),
    ("ICICIBANK", "ICICI Bank", "Banking"),
    ("SBIN", "State Bank of India", "Banking"),
    ("KOTAKBANK", "Kotak Mahindra Bank", "Banking"),
    ("AXISBANK", "Axis Bank", "Banking"),
    ("INDUSINDBK", "IndusInd Bank", "Banking"),
    ("BANKBARODA", "Bank of Baroda", "Banking"),
    ("PNB", "Punjab National Bank", "Banking"),
    ("CANBK", "Canara Bank", "Banking"),
    ("FEDERALBNK", "Federal Bank", "Banking"),
    ("AUBANK", "AU Small Finance Bank", "Banking"),
    ("BANDHANBNK", "Bandhan Bank", "Banking"),
    ("IDFCFIRSTB", "IDFC First Bank", "Banking"),
    ("BAJFINANCE", "Bajaj Finance", "NBFC"),
    ("BAJAJFINSV", "Bajaj Finserv", "NBFC"),
    ("SHRIRAMFIN", "Shriram Finance", "NBFC"),
    ("CHOLAFIN", "Cholamandalam Inv", "NBFC"),
    ("MUTHOOTFIN", "Muthoot Finance", "NBFC"),
    ("JIOFIN", "Jio Financial", "NBFC"),
    ("LICHSGFIN", "LIC Housing Finance", "NBFC"),
    ("PFC", "Power Finance Corp", "NBFC"),
    ("RECLTD", "REC Ltd", "NBFC"),
    ("HDFCLIFE", "HDFC Life", "Insurance"),
    ("SBILIFE", "SBI Life", "Insurance"),
    ("BSE", "BSE Ltd", "Capital Mkts"),
    ("MCX", "Multi Commodity Exch", "Capital Mkts"),
    ("CDSL", "CDSL", "Capital Mkts"),
    ("ANGELONE", "Angel One", "Capital Mkts"),
    ("TCS", "Tata Consultancy", "IT Services"),
    ("INFY", "Infosys Ltd", "IT Services"),
    ("HCLTECH", "HCL Technologies", "IT Services"),
    ("WIPRO", "Wipro Ltd", "IT Services"),
    ("TECHM", "Tech Mahindra", "IT Services"),
    ("LTIM", "LTIMindtree", "IT Services"),
    ("PERSISTENT", "Persistent Systems", "IT Services"),
    ("COFORGE", "Coforge Ltd", "IT Services"),
    ("MPHASIS", "Mphasis Ltd", "IT Services"),
    ("M&M", "Mahindra & Mahindra", "Auto"),
    ("MARUTI", "Maruti Suzuki", "Auto"),
    ("BAJAJ-AUTO", "Bajaj Auto", "Auto"),
    ("EICHERMOT", "Eicher Motors", "Auto"),
    ("HEROMOTOCO", "Hero MotoCorp", "Auto"),
    ("TVSMOTOR", "TVS Motor", "Auto"),
    ("ASHOKLEY", "Ashok Leyland", "Auto"),
    ("BHARATFORG", "Bharat Forge", "Auto"),
    ("MOTHERSON", "Samvardhana Motherson", "Auto"),
    ("TMPV", "Tata Motors PV", "Auto"),
    ("TMCV", "Tata Motors CV", "Auto"),
    ("SUNPHARMA", "Sun Pharmaceutical", "Pharma"),
    ("DRREDDY", "Dr. Reddy's Labs", "Pharma"),
    ("CIPLA", "Cipla Ltd", "Pharma"),
    ("DIVISLAB", "Divi's Labs", "Pharma"),
    ("LUPIN", "Lupin Ltd", "Pharma"),
    ("AUROPHARMA", "Aurobindo Pharma", "Pharma"),
    ("TORNTPHARM", "Torrent Pharma", "Pharma"),
    ("BIOCON", "Biocon Ltd", "Pharma"),
    ("APOLLOHOSP", "Apollo Hospitals", "Healthcare"),
    ("MAXHEALTH", "Max Healthcare", "Healthcare"),
    ("HINDUNILVR", "Hindustan Unilever", "FMCG"),
    ("ITC", "ITC Ltd", "FMCG"),
    ("NESTLEIND", "Nestle India", "FMCG"),
    ("BRITANNIA", "Britannia Industries", "FMCG"),
    ("TATACONSUM", "Tata Consumer", "FMCG"),
    ("DABUR", "Dabur India", "FMCG"),
    ("MARICO", "Marico Ltd", "FMCG"),
    ("GODREJCP", "Godrej Consumer", "FMCG"),
    ("COLPAL", "Colgate-Palmolive", "FMCG"),
    ("TITAN", "Titan Company", "Consumer"),
    ("TRENT", "Trent Ltd", "Retail"),
    ("DMART", "Avenue Supermarts", "Retail"),
    ("ETERNAL", "Eternal Ltd", "Consumer Tech"),
    ("INDHOTEL", "Indian Hotels", "Hospitality"),
    ("ASIANPAINT", "Asian Paints", "Paints"),
    ("PIDILITIND", "Pidilite Industries", "Chemicals"),
    ("VOLTAS", "Voltas Ltd", "Consumer"),
    ("HAVELLS", "Havells India", "Consumer"),
    ("RELIANCE", "Reliance Industries", "Oil & Gas"),
    ("ONGC", "ONGC", "Oil & Gas"),
    ("BPCL", "BPCL", "Oil & Gas"),
    ("IOC", "Indian Oil Corp", "Oil & Gas"),
    ("GAIL", "GAIL India", "Oil & Gas"),
    ("NTPC", "NTPC Ltd", "Power"),
    ("POWERGRID", "Power Grid Corp", "Power"),
    ("TATAPOWER", "Tata Power", "Power"),
    ("COALINDIA", "Coal India", "Metals & Mining"),
    ("LT", "Larsen & Toubro", "Infra"),
    ("ADANIENT", "Adani Enterprises", "Conglomerate"),
    ("ADANIPORTS", "Adani Ports", "Infra"),
    ("ULTRACEMCO", "UltraTech Cement", "Cement"),
    ("AMBUJACEM", "Ambuja Cements", "Cement"),
    ("GRASIM", "Grasim Industries", "Cement"),
    ("SHREECEM", "Shree Cement", "Cement"),
    ("DLF", "DLF Ltd", "Realty"),
    ("GODREJPROP", "Godrej Properties", "Realty"),
    ("TATASTEEL", "Tata Steel", "Metals"),
    ("HINDALCO", "Hindalco Industries", "Metals"),
    ("JSWSTEEL", "JSW Steel", "Metals"),
    ("VEDL", "Vedanta Ltd", "Metals"),
    ("NATIONALUM", "National Aluminium", "Metals"),
    ("SAIL", "SAIL", "Metals"),
    ("NMDC", "NMDC Ltd", "Metals"),
    ("BHARTIARTL", "Bharti Airtel", "Telecom"),
    ("INDUSTOWER", "Indus Towers", "Telecom"),
    ("BEL", "Bharat Electronics", "Defence"),
    ("HAL", "Hindustan Aeronautics", "Defence"),
    ("BHEL", "BHEL", "Capital Goods"),
    ("SIEMENS", "Siemens Ltd", "Capital Goods"),
    ("ABB", "ABB India", "Capital Goods"),
    ("CUMMINSIND", "Cummins India", "Capital Goods"),
    ("INDIGO", "InterGlobe Aviation", "Aviation"),
    ("CONCOR", "Container Corp", "Logistics"),
    ("IRCTC", "IRCTC", "Railways"),
    ("SRF", "SRF Ltd", "Chemicals"),
    ("UPL", "UPL Ltd", "Agrochem"),
    ("PIIND", "PI Industries", "Agrochem"),
]


def round_level(price: float) -> int:
    """Round support/resistance levels cleanly to NSE-style strike increments."""
    if price < 500:
        step = 1
    elif price < 2500:
        step = 5
    else:
        step = 10
    return int(round(price / step) * step)


def norm_cdf(z: float) -> float:
    """Standard normal cumulative distribution function."""
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def compute_rsi(close: pd.Series, period: int = 14) -> float:
    """Wilder's 14-period RSI."""
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = (-delta).clip(lower=0.0)
    avg_gain = gain.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()

    last_gain = float(avg_gain.iloc[-1]) if pd.notna(avg_gain.iloc[-1]) else 0.0
    last_loss = float(avg_loss.iloc[-1]) if pd.notna(avg_loss.iloc[-1]) else 0.0
    if last_loss == 0.0:
        return 100.0 if last_gain > 0.0 else 50.0
    rs = last_gain / last_loss
    return float(np.clip(100.0 - (100.0 / (1.0 + rs)), 0.0, 100.0))


def compute_atr(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> float:
    """14-period Average True Range."""
    prev_close = close.shift(1)
    tr = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr = tr.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    val = atr.iloc[-1]
    return float(val) if pd.notna(val) else float((high - low).iloc[-14:].mean())


def compute_adx(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> tuple[float, float, float]:
    """Return (ADX, +DI, -DI) using Wilder smoothing."""
    prev_close = close.shift(1)
    tr = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)

    up_move = high.diff()
    down_move = -low.diff()
    plus_dm = pd.Series(
        np.where((up_move > down_move) & (up_move > 0), up_move, 0.0),
        index=close.index,
    )
    minus_dm = pd.Series(
        np.where((down_move > up_move) & (down_move > 0), down_move, 0.0),
        index=close.index,
    )

    atr = tr.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean().replace(0.0, np.nan)
    plus_di = 100.0 * plus_dm.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean() / atr
    minus_di = 100.0 * minus_dm.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean() / atr
    di_sum = (plus_di + minus_di).replace(0.0, np.nan)
    dx = 100.0 * (plus_di - minus_di).abs() / di_sum
    adx = dx.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()

    return (
        float(adx.iloc[-1]) if pd.notna(adx.iloc[-1]) else 20.0,
        float(plus_di.iloc[-1]) if pd.notna(plus_di.iloc[-1]) else 20.0,
        float(minus_di.iloc[-1]) if pd.notna(minus_di.iloc[-1]) else 20.0,
    )


def estimate_pop(cmp: float, key_level: float, hv20_pct: float, horizon_days: int = 20) -> int:
    """
    Model Probability of Profit (%) approximation over ~1 monthly cycle (20 trading days).
    Computes log-distance Z-score from CMP to Key Support/Resistance using realized 20D HV.
    Note: Realized-HV approximation (not live option-chain IV/delta).
    """
    if cmp <= 0 or key_level <= 0:
        return 65
    sigma_annual = max(0.12, min(0.85, hv20_pct / 100.0))
    sigma_period = sigma_annual * math.sqrt(horizon_days / 252.0)
    z = abs(math.log(cmp / key_level)) / max(sigma_period, 1e-6)
    pop = norm_cdf(z) * 100.0
    return int(round(max(50.0, min(96.0, pop))))


def conviction_label(score: int) -> str:
    if score >= 85:
        return "HIGH"
    if score >= 72:
        return "STRONG"
    return "MODERATE"


def extract_ticker_df(raw: pd.DataFrame, yahoo_ticker: str) -> pd.DataFrame | None:
    """Safely extract OHLCV DataFrame for a single ticker from yfinance batch output."""
    try:
        if isinstance(raw.columns, pd.MultiIndex):
            if yahoo_ticker not in raw.columns.get_level_values(0):
                return None
            df = raw[yahoo_ticker].copy()
        else:
            df = raw.copy()
        needed = ["High", "Low", "Close", "Volume"]
        if any(col not in df.columns for col in needed):
            return None
        df = df[needed].dropna(subset=["High", "Low", "Close"])
        if len(df) < 60:
            return None
        return df
    except Exception:
        return None


def download_market_data() -> pd.DataFrame:
    """Batch download 1Y daily OHLCV bars for all NSE symbols."""
    tickers = [f"{sym}.NS" for sym, _, _ in UNIVERSE]
    return yf.download(
        tickers=tickers,
        period="1y",
        interval="1d",
        group_by="ticker",
        auto_adjust=True,
        threads=True,
        progress=False,
    )


def analyze_stock(symbol: str, name: str, sector: str, df: pd.DataFrame) -> dict[str, Any] | None:
    """Compute directional bias, key S1/R1 level, model POP, and 0-100 conviction."""
    try:
        close = df["Close"].astype(float)
        high = df["High"].astype(float)
        low = df["Low"].astype(float)
        volume = df["Volume"].astype(float).fillna(0.0)

        cmp = float(close.iloc[-1])
        prev_close = float(close.iloc[-2])
        if cmp <= 0 or prev_close <= 0:
            return None

        chg_pct = ((cmp - prev_close) / prev_close) * 100.0
        ema20 = float(close.ewm(span=20, adjust=False).mean().iloc[-1])
        ema50 = float(close.ewm(span=50, adjust=False).mean().iloc[-1])
        long_span = 200 if len(close) >= 200 else 100
        ema_long = float(close.ewm(span=long_span, adjust=False).mean().iloc[-1])
        ema20_prev = float(close.ewm(span=20, adjust=False).mean().iloc[-6])

        rsi = compute_rsi(close, 14)
        atr = compute_atr(high, low, close, 14)
        adx, plus_di, minus_di = compute_adx(high, low, close, 14)

        log_rets = np.log(close / close.shift(1)).dropna()
        hv20 = float(log_rets.iloc[-20:].std() * math.sqrt(252) * 100.0) if len(log_rets) >= 20 else 24.0

        vol_avg20 = float(volume.iloc[-21:-1].mean()) if len(volume) >= 21 else float(volume.mean())
        vol_ratio = float(volume.iloc[-1] / vol_avg20) if vol_avg20 > 0 else 1.0

        # Signed trend strength score (-100 bearish to +100 bullish)
        trend_score = 0.0
        trend_score += 22.0 if cmp > ema20 else -22.0
        trend_score += 24.0 if ema20 > ema50 else -24.0
        trend_score += 20.0 if cmp > ema_long else -20.0
        trend_score += 12.0 if ema20 > ema20_prev else -12.0
        trend_score += 14.0 if plus_di > minus_di else -14.0

        # Momentum alignment (avoid extreme exhaustion)
        if 52 <= rsi <= 74:
            trend_score += 10.0
        elif 26 <= rsi <= 48:
            trend_score -= 10.0
        elif rsi > 78:
            trend_score -= 4.0
        elif rsi < 22:
            trend_score += 4.0

        is_bullish = trend_score >= 0
        bias = "bullish" if is_bullish else "bearish"

        # Key Support (S1) for Bullish / Key Resistance (R1) for Bearish
        if is_bullish:
            swing_low = float(low.iloc[-20:].min())
            atr_support = cmp - (1.8 * atr)
            raw_level = swing_low if swing_low < cmp * 0.985 else atr_support
            raw_level = min(raw_level, cmp * 0.98)
            raw_level = max(raw_level, cmp * 0.89)
        else:
            swing_high = float(high.iloc[-20:].max())
            atr_resist = cmp + (1.8 * atr)
            raw_level = swing_high if swing_high > cmp * 1.015 else atr_resist
            raw_level = max(raw_level, cmp * 1.02)
            raw_level = min(raw_level, cmp * 1.11)

        key_level = round_level(raw_level)
        pop_pct = estimate_pop(cmp, key_level, hv20, horizon_days=20)

        # Conviction rating (0-100) combining trend clarity, ADX, cushion & volume
        base_alignment = min(56.0, abs(trend_score) * 0.56)
        adx_bonus = min(18.0, max(0.0, (adx - 14.0) * 0.85))
        rsi_bonus = 10.0 if (is_bullish and 52 <= rsi <= 72) or (not is_bullish and 28 <= rsi <= 48) else 4.0
        vol_bonus = min(8.0, max(2.0, (vol_ratio - 0.6) * 6.0))
        pop_bonus = min(8.0, max(0.0, (pop_pct - 62) * 0.35))

        conviction = int(round(max(45.0, min(97.0, base_alignment + adx_bonus + rsi_bonus + vol_bonus + pop_bonus))))

        return {
            "symbol": symbol,
            "name": name,
            "sector": sector,
            "bias": bias,
            "cmp": round(cmp, 2),
            "chg_pct": round(chg_pct, 2),
            "key_level": key_level,
            "sr": {
                "support": key_level if is_bullish else round_level(float(low.iloc[-20:].min())),
                "resistance": key_level if not is_bullish else round_level(float(high.iloc[-20:].max())),
            },
            "pop_pct": pop_pct,
            "rating": conviction,
            "conviction": conviction,
            "conviction_label": conviction_label(conviction),
            "hv20": round(hv20, 1),
            "signed_score": round(trend_score, 1),
        }
    except Exception:
        return None


def load_json_safe(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def update_history(
    bullish: list[dict[str, Any]],
    bearish: list[dict[str, Any]],
    latest_prices: dict[str, float],
    today_str: str,
    updated_at: str,
    log_new_session: bool,
) -> dict[str, Any]:
    """Maintain rolling 30D sessions and refresh latest closing prices on all tracked calls."""
    existing = load_json_safe(HISTORY_PATH) or {}
    sessions: list[dict[str, Any]] = existing.get("sessions", []) if isinstance(existing, dict) else []

    cutoff_dt = datetime.now(IST).date() - timedelta(days=HISTORY_ROLLING_DAYS)
    kept_sessions: list[dict[str, Any]] = []
    has_today = False

    for sess in sessions:
        s_date = str(sess.get("date", ""))[:10]
        try:
            dt = datetime.strptime(s_date, "%Y-%m-%d").date()
        except ValueError:
            continue
        if dt < cutoff_dt:
            continue
        if s_date == today_str:
            has_today = True

        updated_picks = []
        for p in sess.get("picks", []):
            sym = str(p.get("symbol", "")).upper().strip()
            if not sym:
                continue
            call_price = float(p.get("call_price", 0.0) or 0.0)
            now_price = latest_prices.get(sym, float(p.get("now_price", call_price) or call_price))
            updated_picks.append(
                {
                    "symbol": sym,
                    "bias": str(p.get("bias", "bullish")).lower(),
                    "call_price": round(call_price, 2),
                    "now_price": round(now_price, 2),
                }
            )
        if updated_picks:
            kept_sessions.append({"date": s_date, "picks": updated_picks})

    if log_new_session and not has_today:
        today_picks = []
        for s in bullish[:TOP_HISTORY_PER_SIDE]:
            today_picks.append(
                {
                    "symbol": s["symbol"],
                    "bias": "bullish",
                    "call_price": s["cmp"],
                    "now_price": s["cmp"],
                }
            )
        for s in bearish[:TOP_HISTORY_PER_SIDE]:
            today_picks.append(
                {
                    "symbol": s["symbol"],
                    "bias": "bearish",
                    "call_price": s["cmp"],
                    "now_price": s["cmp"],
                }
            )
        if today_picks:
            kept_sessions.append({"date": today_str, "picks": today_picks})

    kept_sessions.sort(key=lambda x: x["date"], reverse=True)
    return {
        "version": VERSION,
        "updated_at": updated_at,
        "sessions": kept_sessions,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="PulseF&O v8 Daily NSE Scanner")
    parser.add_argument(
        "--mode",
        choices=["full", "update"],
        default="full",
        help="'full' runs a fresh scan & logs today's picks; 'update' refreshes prices only.",
    )
    args = parser.parse_args()

    now_ist = datetime.now(IST)
    today_str = now_ist.strftime("%Y-%m-%d")
    updated_at = now_ist.strftime("%d %b %Y · %H:%M IST")

    print(f"Downloading NSE data for {len(UNIVERSE)} stocks ({VERSION}, {args.mode} mode)...")
    raw = download_market_data()

    latest_prices: dict[str, float] = {}
    latest_chg: dict[str, float] = {}
    results: list[dict[str, Any]] = []

    for symbol, name, sector in UNIVERSE:
        df = extract_ticker_df(raw, f"{symbol}.NS")
        if df is None:
            continue
        close = df["Close"].astype(float)
        cmp = float(close.iloc[-1])
        prev = float(close.iloc[-2])
        if cmp > 0:
            latest_prices[symbol] = cmp
            latest_chg[symbol] = ((cmp - prev) / prev) * 100.0 if prev > 0 else 0.0

        item = analyze_stock(symbol, name, sector, df)
        if item is not None:
            results.append(item)

    if not results:
        raise RuntimeError("No valid NSE stock data retrieved from yfinance.")

    existing_picks = load_json_safe(PICKS_PATH)

    if args.mode == "update" and existing_picks and existing_picks.get("bullish"):
        # Preserve morning signal list, update CMP & 1D % change only
        for arr_key in ("bullish", "bearish"):
            for item in existing_picks.get(arr_key, []):
                sym = item.get("symbol", "")
                if sym in latest_prices:
                    item["cmp"] = round(latest_prices[sym], 2)
                    item["chg_pct"] = round(latest_chg.get(sym, item.get("chg_pct", 0.0)), 2)
        existing_picks["version"] = VERSION
        existing_picks["updated_at"] = updated_at
        bullish = existing_picks.get("bullish", [])
        bearish = existing_picks.get("bearish", [])
        PICKS_PATH.write_text(json.dumps(existing_picks, indent=2), encoding="utf-8")
        history_obj = update_history(bullish, bearish, latest_prices, today_str, updated_at, log_new_session=False)
    else:
        bullish = sorted(
            [r for r in results if r["bias"] == "bullish" and r["conviction"] >= 62],
            key=lambda x: (x["conviction"], x["pop_pct"]),
            reverse=True,
        )[:MAX_SIGNALS_PER_SIDE]
        bearish = sorted(
            [r for r in results if r["bias"] == "bearish" and r["conviction"] >= 62],
            key=lambda x: (x["conviction"], x["pop_pct"]),
            reverse=True,
        )[:MAX_SIGNALS_PER_SIDE]

        picks_obj = {
            "version": VERSION,
            "updated_at": updated_at,
            "universe_scanned": len(results),
            "bullish": bullish,
            "bearish": bearish,
            "all_stocks": {
                r["symbol"]: {
                    "symbol": r["symbol"],
                    "name": r["name"],
                    "sector": r["sector"],
                    "bias": r["bias"],
                    "cmp": r["cmp"],
                    "chg_pct": r["chg_pct"],
                    "key_level": r["key_level"],
                    "pop_pct": r["pop_pct"],
                    "conviction": r["conviction"],
                    "conviction_label": r["conviction_label"],
                }
                for r in results
            },
        }
        PICKS_PATH.write_text(json.dumps(picks_obj, indent=2), encoding="utf-8")
        history_obj = update_history(bullish, bearish, latest_prices, today_str, updated_at, log_new_session=True)

    HISTORY_PATH.write_text(json.dumps(history_obj, indent=2), encoding="utf-8")
    print(f"Done: {len(bullish)} bullish, {len(bearish)} bearish, {len(history_obj['sessions'])} rolling sessions.")


if __name__ == "__main__":
    main()
