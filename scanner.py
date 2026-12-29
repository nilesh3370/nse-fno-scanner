"""
PulseF&O v8 — Live 30-Min NSE F&O Scanner
Generates strictly:
  - picks.json   (Bullish & Bearish stocks with CMP, Key S1/R1, Model POP %, Conviction, intraday NEW flag)
  - history.json (Rolling 30-day forward-tracked directional stock move log with cooldown)

Usage:
  python scanner.py --mode full     # Pre-open / every 30m live scan: fresh eligible stocks + 30D move refresh
  python scanner.py --mode update   # Post-close run: keep day's signals, refresh settled CMP & 30D moves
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

PICKS_PATH = Path("picks.json")
HISTORY_PATH = Path("history.json")
MAX_SIGNALS_PER_SIDE = 12
TOP_HISTORY_PER_SIDE = 4
HISTORY_ROLLING_DAYS = 31
HISTORY_COOLDOWN_DAYS = 15
DOWNLOAD_CHUNK_SIZE = 40
MIN_REQUIRED_BARS = 35
VERSION = "v8"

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
    if price < 500:
        step = 1
    elif price < 2500:
        step = 5
    else:
        step = 10
    return int(round(price / step) * step)


def norm_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def compute_rsi(close: pd.Series, period: int = 14) -> float:
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = (-delta).clip(lower=0.0)
    avg_gain = gain.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    lg = float(avg_gain.iloc[-1]) if pd.notna(avg_gain.iloc[-1]) else 0.0
    ll = float(avg_loss.iloc[-1]) if pd.notna(avg_loss.iloc[-1]) else 0.0
    if ll == 0.0:
        return 100.0 if lg > 0.0 else 50.0
    return float(np.clip(100.0 - (100.0 / (1.0 + (lg / ll))), 0.0, 100.0))


def compute_atr(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> float:
    prev_close = close.shift(1)
    tr = pd.concat([high - low, (high - prev_close).abs(), (low - prev_close).abs()], axis=1).max(axis=1)
    val = tr.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean().iloc[-1]
    return float(val) if pd.notna(val) else float((high - low).iloc[-14:].mean())


def compute_adx(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> tuple[float, float, float]:
    prev_close = close.shift(1)
    tr = pd.concat([high - low, (high - prev_close).abs(), (low - prev_close).abs()], axis=1).max(axis=1)
    up_move = high.diff()
    down_move = -low.diff()
    plus_dm = pd.Series(np.where((up_move > down_move) & (up_move > 0), up_move, 0.0), index=close.index)
    minus_dm = pd.Series(np.where((down_move > up_move) & (down_move > 0), down_move, 0.0), index=close.index)
    atr = tr.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean().replace(0.0, np.nan)
    plus_di = 100.0 * plus_dm.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean() / atr
    minus_di = 100.0 * minus_dm.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean() / atr
    dx = 100.0 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0.0, np.nan)
    adx = dx.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    return (
        float(adx.iloc[-1]) if pd.notna(adx.iloc[-1]) else 20.0,
        float(plus_di.iloc[-1]) if pd.notna(plus_di.iloc[-1]) else 20.0,
        float(minus_di.iloc[-1]) if pd.notna(minus_di.iloc[-1]) else 20.0,
    )


def estimate_pop(cmp: float, key_level: float, hv20_pct: float, horizon_days: int = 20) -> int:
    if cmp <= 0 or key_level <= 0:
        return 65
    sigma_period = max(0.12, min(0.85, hv20_pct / 100.0)) * math.sqrt(horizon_days / 252.0)
    z = abs(math.log(cmp / key_level)) / max(sigma_period, 1e-6)
    return int(round(max(50.0, min(96.0, norm_cdf(z) * 100.0))))


def conviction_label(score: int) -> str:
    return "HIGH" if score >= 85 else "STRONG" if score >= 72 else "MODERATE"


def download_market_data() -> dict[str, pd.DataFrame]:
    tickers = [f"{sym}.NS" for sym, _, _ in UNIVERSE]
    frames: dict[str, pd.DataFrame] = {}
    for i in range(0, len(tickers), DOWNLOAD_CHUNK_SIZE):
        chunk = tickers[i : i + DOWNLOAD_CHUNK_SIZE]
        try:
            raw = yf.download(tickers=chunk, period="1y", interval="1d", group_by="ticker", auto_adjust=True, threads=True, progress=False)
            if raw is None or raw.empty:
                continue
            for t in chunk:
                df = extract_ticker_df(raw, t)
                if df is not None:
                    frames[t] = df
        except Exception as exc:
            print(f"Warning: batch {i // DOWNLOAD_CHUNK_SIZE + 1} failed ({exc}); continuing.")
    return frames


def extract_ticker_df(raw: pd.DataFrame | dict[str, pd.DataFrame], yahoo_ticker: str) -> pd.DataFrame | None:
    try:
        if isinstance(raw, dict):
            df = raw.get(yahoo_ticker)
            if df is None:
                return None
        elif isinstance(raw.columns, pd.MultiIndex):
            lvl0 = raw.columns.get_level_values(0)
            lvl1 = raw.columns.get_level_values(1)
            if yahoo_ticker in lvl0:
                df = raw[yahoo_ticker].copy()
            elif yahoo_ticker in lvl1:
                df = raw.xs(yahoo_ticker, axis=1, level=1).copy()
            else:
                return None
        else:
            df = raw.copy()
        if df.columns.duplicated().any():
            df = df.loc[:, ~df.columns.duplicated()]
        req = ["Open", "High", "Low", "Close", "Volume"]
        if not all(c in df.columns for c in req):
            return None
        df = df[req].dropna(subset=["Close", "High", "Low"])
        return df if len(df) >= MIN_REQUIRED_BARS else None
    except Exception:
        return None


def compute_intraday_vol_ratio(volume: pd.Series, last_bar_dt: Any, now_ist: datetime) -> float:
    vol_avg20 = float(volume.iloc[-21:-1].mean()) if len(volume) >= 21 else float(volume.mean())
    if not math.isfinite(vol_avg20) or vol_avg20 <= 0:
        return 1.0
    last_vol = float(volume.iloc[-1])
    if not math.isfinite(last_vol) or last_vol < 0:
        return 1.0
    try:
        bar_date = pd.Timestamp(last_bar_dt).date()
    except Exception:
        bar_date = None
    if bar_date == now_ist.date():
        m = now_ist.hour * 60 + now_ist.minute
        if 555 <= m < 930:
            elapsed = m - 555 - 10
            if elapsed < 20 or last_vol <= 0:
                return 1.0
            return float(min(4.0, (last_vol * (375.0 / elapsed)) / vol_avg20))
    return float(min(4.0, last_vol / vol_avg20))


def analyze_stock(symbol: str, name: str, sector: str, df: pd.DataFrame, now_ist: datetime | None = None) -> dict[str, Any] | None:
    try:
        now_ref = now_ist or datetime.now(IST)
        close = df["Close"].squeeze().astype(float)
        high = df["High"].squeeze().astype(float)
        low = df["Low"].squeeze().astype(float)
        volume = df["Volume"].squeeze().astype(float).fillna(0.0)
        cmp, prev = float(close.iloc[-1]), float(close.iloc[-2])
        if not (math.isfinite(cmp) and math.isfinite(prev)) or cmp <= 0 or prev <= 0:
            return None
        chg_pct = ((cmp - prev) / prev) * 100.0
        ema20 = float(close.ewm(span=20, adjust=False).mean().iloc[-1])
        ema50 = float(close.ewm(span=50, adjust=False).mean().iloc[-1])
        ema_long = float(close.ewm(span=(200 if len(close) >= 200 else 100), adjust=False).mean().iloc[-1])
        ema20_prev = float(close.ewm(span=20, adjust=False).mean().iloc[-6])
        rsi = compute_rsi(close, 14)
        atr = compute_atr(high, low, close, 14)
        adx, plus_di, minus_di = compute_adx(high, low, close, 14)
        log_rets = np.log(close / close.shift(1)).replace([np.inf, -np.inf], np.nan).dropna()
        hv20 = float(log_rets.iloc[-20:].std() * math.sqrt(252) * 100.0) if len(log_rets) >= 20 else 24.0
        if not math.isfinite(hv20) or hv20 <= 0:
            hv20 = 24.0
        vol_ratio = compute_intraday_vol_ratio(volume, df.index[-1], now_ref)
        score = 0.0
        score += 22.0 if cmp > ema20 else -22.0
        score += 24.0 if ema20 > ema50 else -24.0
        score += 20.0 if cmp > ema_long else -20.0
        score += 12.0 if ema20 > ema20_prev else -12.0
        score += 14.0 if plus_di > minus_di else -14.0
        if 52 <= rsi <= 74:
            score += 10.0
        elif 26 <= rsi <= 48:
            score -= 10.0
        elif rsi > 78:
            score -= 4.0
        elif rsi < 22:
            score += 4.0
        is_bull = score >= 0
        bias = "bullish" if is_bull else "bearish"
        if is_bull:
            sl = float(low.iloc[-20:].min())
            raw_lvl = max(cmp * 0.89, min(cmp * 0.98, sl if sl < cmp * 0.985 else cmp - 1.8 * atr))
        else:
            sh = float(high.iloc[-20:].max())
            raw_lvl = min(cmp * 1.11, max(cmp * 1.02, sh if sh > cmp * 1.015 else cmp + 1.8 * atr))
        key_level = round_level(raw_lvl)
        pop_pct = estimate_pop(cmp, key_level, hv20, 20)
        conv = int(round(max(45.0, min(97.0,
            min(56.0, abs(score) * 0.56)
            + min(18.0, max(0.0, (adx - 14.0) * 0.85))
            + (10.0 if (is_bull and 52 <= rsi <= 72) or (not is_bull and 28 <= rsi <= 48) else 4.0)
            + min(8.0, max(2.0, (vol_ratio - 0.6) * 6.0))
            + min(8.0, max(0.0, (pop_pct - 62) * 0.35))
        ))))
        return {
            "symbol": symbol, "name": name, "sector": sector, "bias": bias,
            "cmp": round(cmp, 2), "chg_pct": round(chg_pct, 2), "key_level": key_level,
            "sr": {
                "support": key_level if is_bull else round_level(float(low.iloc[-20:].min())),
                "resistance": key_level if not is_bull else round_level(float(high.iloc[-20:].max())),
            },
            "pop_pct": pop_pct, "rating": conv, "conviction": conv,
            "conviction_label": conviction_label(conv), "hv20": round(hv20, 1), "signed_score": round(score, 1),
        }
    except Exception:
        return None


def load_json_safe(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def update_history(bullish: list[dict[str, Any]], bearish: list[dict[str, Any]], latest_prices: dict[str, float], today_str: str, updated_at: str, log_new_session: bool) -> dict[str, Any]:
    existing = load_json_safe(HISTORY_PATH) or {}
    sessions = existing.get("sessions", []) if isinstance(existing, dict) else []
    cutoff_dt = datetime.now(IST).date() - timedelta(days=HISTORY_ROLLING_DAYS)
    cooldown_dt = datetime.now(IST).date() - timedelta(days=HISTORY_COOLDOWN_DAYS)
    recent_symbols: set[str] = set()
    kept: list[dict[str, Any]] = []
    has_today = False
    for sess in sessions:
        if not isinstance(sess, dict):
            continue
        s_date = str(sess.get("date", ""))[:10]
        try:
            dt = datetime.strptime(s_date, "%Y-%m-%d").date()
        except ValueError:
            continue
        if dt < cutoff_dt:
            continue
        if s_date == today_str:
            has_today = True
        picks = []
        for p in sess.get("picks", []):
            if not isinstance(p, dict):
                continue
            sym = str(p.get("symbol", "")).upper().strip()
            cp = float(p.get("call_price", 0.0) or 0.0)
            if not sym or cp <= 0:
                continue
            if dt >= cooldown_dt and s_date != today_str:
                recent_symbols.add(sym)
            np_val = latest_prices.get(sym, float(p.get("now_price", cp) or cp))
            picks.append({"symbol": sym, "bias": str(p.get("bias", "bullish")).lower(), "call_price": round(cp, 2), "now_price": round(np_val, 2)})
        if picks:
            kept.append({"date": s_date, "picks": picks})
    if log_new_session and not has_today:
        today_picks = [
            {"symbol": s["symbol"], "bias": "bullish", "call_price": s["cmp"], "now_price": s["cmp"]}
            for s in [x for x in bullish if x["symbol"] not in recent_symbols][:TOP_HISTORY_PER_SIDE]
        ] + [
            {"symbol": s["symbol"], "bias": "bearish", "call_price": s["cmp"], "now_price": s["cmp"]}
            for s in [x for x in bearish if x["symbol"] not in recent_symbols][:TOP_HISTORY_PER_SIDE]
        ]
        if today_picks:
            kept.append({"date": today_str, "picks": today_picks})
    kept.sort(key=lambda x: x["date"], reverse=True)
    return {"version": VERSION, "updated_at": updated_at, "sessions": kept}


def main() -> None:
    parser = argparse.ArgumentParser(description="PulseF&O v8 Live 30m NSE Scanner")
    parser.add_argument("--mode", choices=["full", "update"], default="full")
    args = parser.parse_args()
    now_ist = datetime.now(IST)
    today_str = now_ist.strftime("%Y-%m-%d")
    scan_hhmm = now_ist.strftime("%H:%M")
    updated_at = now_ist.strftime("%d %b %Y · %H:%M IST")
    raw = download_market_data()
    latest_prices: dict[str, float] = {}
    latest_chg: dict[str, float] = {}
    results: list[dict[str, Any]] = []
    for symbol, name, sector in UNIVERSE:
        df = extract_ticker_df(raw, f"{symbol}.NS")
        if df is None:
            continue
        close = df["Close"].squeeze().astype(float)
        cmp, prev = float(close.iloc[-1]), float(close.iloc[-2])
        if math.isfinite(cmp) and cmp > 0:
            latest_prices[symbol] = cmp
            latest_chg[symbol] = ((cmp - prev) / prev) * 100.0 if (math.isfinite(prev) and prev > 0) else 0.0
        item = analyze_stock(symbol, name, sector, df, now_ist)
        if item is not None:
            results.append(item)
    if not results:
        raise RuntimeError("No valid NSE stock data retrieved from yfinance.")
    existing = load_json_safe(PICKS_PATH)
    if args.mode == "update" and existing and (existing.get("bullish") or existing.get("bearish")):
        for arr_key in ("bullish", "bearish"):
            for it in existing.get(arr_key, []):
                sym = str(it.get("symbol", ""))
                if sym in latest_prices:
                    it["cmp"] = round(latest_prices[sym], 2)
                    it["chg_pct"] = round(latest_chg.get(sym, float(it.get("chg_pct", 0.0))), 2)
        if isinstance(existing.get("all_stocks"), dict):
            for sym, obj in existing["all_stocks"].items():
                if sym in latest_prices and isinstance(obj, dict):
                    obj["cmp"] = round(latest_prices[sym], 2)
                    obj["chg_pct"] = round(latest_chg.get(sym, float(obj.get("chg_pct", 0.0))), 2)
        existing["version"] = VERSION
        existing["scan_interval"] = "30m"
        existing["updated_at"] = updated_at
        bullish, bearish = existing.get("bullish", []), existing.get("bearish", [])
        PICKS_PATH.write_text(json.dumps(existing, indent=2), encoding="utf-8")
        history_obj = update_history(bullish, bearish, latest_prices, today_str, updated_at, False)
    else:
        bullish = sorted([r for r in results if r["bias"] == "bullish" and r["conviction"] >= 62], key=lambda x: (x["conviction"], x["pop_pct"]), reverse=True)[:MAX_SIGNALS_PER_SIDE]
        bearish = sorted([r for r in results if r["bias"] == "bearish" and r["conviction"] >= 62], key=lambda x: (x["conviction"], x["pop_pct"]), reverse=True)[:MAX_SIGNALS_PER_SIDE]
        same_day = bool(existing and str(existing.get("scan_date", "")) == today_str and existing.get("baseline_symbols"))
        if same_day:
            baseline = set(existing.get("baseline_symbols", []))
            first_seen = dict(existing.get("first_seen_map", {}))
        else:
            baseline = {r["symbol"] for r in (bullish + bearish)}
            first_seen = {sym: scan_hhmm for sym in baseline}
        for it in bullish + bearish:
            sym = it["symbol"]
            is_new = same_day and (sym not in baseline)
            if sym not in first_seen:
                first_seen[sym] = scan_hhmm
            it["is_new"] = is_new
            it["added_at"] = first_seen[sym] if is_new else ""
        picks_obj = {
            "version": VERSION, "scan_interval": "30m", "scan_date": today_str, "updated_at": updated_at,
            "universe_scanned": len(results), "baseline_symbols": sorted(baseline), "first_seen_map": first_seen,
            "bullish": bullish, "bearish": bearish,
            "all_stocks": {
                r["symbol"]: {k: r[k] for k in ("symbol", "name", "sector", "bias", "cmp", "chg_pct", "key_level", "pop_pct", "conviction", "conviction_label")}
                for r in results
            },
        }
        PICKS_PATH.write_text(json.dumps(picks_obj, indent=2), encoding="utf-8")
        history_obj = update_history(bullish, bearish, latest_prices, today_str, updated_at, True)
    HISTORY_PATH.write_text(json.dumps(history_obj, indent=2), encoding="utf-8")
    print(f"Done: {len(bullish)} bullish, {len(bearish)} bearish, {len(history_obj['sessions'])} rolling sessions.")


if __name__ == "__main__":
    main()
