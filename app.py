from datetime import datetime
import html
import os
import pandas as pd
from PIL import Image
import requests
import streamlit as st

try:
    from google import genai
except Exception:
    genai = None

try:
    import yfinance as yf
except Exception:
    yf = None

st.set_page_config(
    page_title="أبو صقر لتحليل العملات والأسهم",
    page_icon="🦅",
    layout="wide",
)

def get_secret(key: str, default: str = "") -> str:
    try:
        if key in st.secrets:
            val = str(st.secrets[key]).strip()
            if val:
                return val
    except Exception:
        pass
    return os.getenv(key, default).strip()

def clean_telegram_token(token: str) -> str:
    t = token.strip()
    if t.lower().startswith("bot"):
        t = t[3:].lstrip(":")
    return t

TELEGRAM_TOKEN = clean_telegram_token(get_secret("TELEGRAM_TOKEN", ""))
TELEGRAM_CHAT_ID = get_secret("TELEGRAM_CHAT_ID", "8980683652")
ADMIN_PASSCODE = get_secret("ADMIN_PASSCODE", "saqr2026")
GEMINI_API_KEY = get_secret("GEMINI_API_KEY", "")

def send_telegram_message(text: str, parse_mode: str = "HTML"):
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        return False, "ينقصك TELEGRAM_TOKEN أو TELEGRAM_CHAT_ID في Secrets."
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text[:4090],
        "parse_mode": parse_mode,
        "disable_web_page_preview": True,
    }
    try:
        res = requests.post(url, json=payload, timeout=15)
        if res.status_code == 200:
            return True, "تم إرسال الإشعار إلى تيليجرام بنجاح."
        return False, f"فشل الإرسال ({res.status_code}): {res.text}"
    except Exception as exc:
        return False, f"خطأ في الاتصال بتيليجرام: {exc}"

def _normalize_binance_symbol(symbol: str, quote: str = "USDT") -> str:
    s = symbol.upper().strip().replace(" ", "")
    if "/" in s:
        base, q = s.split("/", 1)
        return f"{base}{q}"
    for suffix in ("USDT", "FDUSD", "BUSD", "USDC", "USD"):
        if s.endswith(suffix) and len(s) > len(suffix):
            return s
    return f"{s}{quote}"

def _is_excluded_symbol(sym_upper: str) -> bool:
    bad_suffixes = ("UPUSDT","DOWNUSDT","BULLUSDT","BEARUSDT","FDUSD","USDC","BUSD","FD")
    return any(sym_upper.endswith(suf) for suf in bad_suffixes)

def evaluate_signal(change_pct: float, liquidity_x: float) -> str:
    if change_pct >= 4.0 and liquidity_x >= 10.0:
        return "شراء قوي 🟢"
    if change_pct > 1.0:
        return "شراء / متابعة 🟢"
    if change_pct <= -4.0:
        return "بيع / حذر 🔴"
    return "انتظار / محايد 🟡"

@st.cache_data(ttl=20, show_spinner=False)
def fetch_liquidity_opportunities(limit: int = 6, market: str = "futures", cache_bust: int = 0):
    _ = cache_bust
    headers = {"User-Agent": "Mozilla/5.0"}
    if market == "futures":
        endpoints = [("Binance Futures", "https://fapi.binance.com/fapi/v1/ticker/24hr")]
    else:
        endpoints = [
            ("Binance Vision", "https://data-api.binance.vision/api/v3/ticker/24hr"),
            ("Binance US", "https://api.binance.us/api/v3/ticker/24hr"),
            ("Binance Spot", "https://api.binance.com/api/v3/ticker/24hr"),
        ]
    tickers = None
    source_used = "غير معروف"
    errors = []
    for label, url in endpoints:
        try:
            res = requests.get(url, headers=headers, timeout=10)
            if res.status_code == 200:
                data = res.json()
                if isinstance(data, list) and data:
                    tickers = data
                    source_used = label
                    break
                errors.append(f"{label}: رد فارغ")
            else:
                errors.append(f"{label}: HTTP {res.status_code}")
        except Exception as exc:
            errors.append(f"{label}: {type(exc).__name__}")
    rows = []
    up_count = down_count = mid_count = 0
    fallback_used = False
    if tickers is not None:
        for item in tickers:
            symbol = str(item.get("symbol", "")).upper()
            if not symbol.endswith("USDT"):
                continue
            base = symbol[:-4]
            if _is_excluded_symbol(base) or _is_excluded_symbol(symbol):
                continue
            try:
                price = float(item.get("lastPrice", 0))
                change = float(item.get("priceChangePercent", 0))
                quote_vol = float(item.get("quoteVolume", 0))
            except Exception:
                continue
            if price <= 0 or quote_vol <= 0:
                continue
            if change >= 5:
                up_count += 1
            elif change <= -5:
                down_count += 1
            else:
                mid_count += 1
            liq_x = round(quote_vol / 1_000_000, 2)
            rows.append({
                "symbol": f"{base}/USDT",
                "raw_symbol": symbol,
                "price": price,
                "change_pct": change,
                "liquidity_x": liq_x,
                "quote_vol": quote_vol,
                "signal": evaluate_signal(change, liq_x),
                "entry_low": price * 0.97,
                "tp1": price * 1.07,
                "tp2": price * 1.15,
                "sl": price * 0.93,
           
