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
    bad_suffixes = (
        "UPUSDT",
        "DOWNUSDT",
        "BULLUSDT",
        "BEARUSDT",
        "FDUSD",
        "USDC",
        "BUSD",
        "FD",
    )
    return any(sym_upper.endswith(suf) for suf in bad_suffixes)


@st.cache_data(ttl=20, show_spinner=False)
def fetch_liquidity_opportunities(limit: int = 6, market: str = "futures", cache_bust: int = 0):
    _ = cache_bust
    headers = {"User-Agent": "Mozilla/5.0"}
    if market == "futures":
        endpoints = [
            ("Binance Futures", "https://fapi.binance.com/fapi/v1/ticker/24hr"),
        ]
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

            rows.append({
                "symbol": f"{base}/USDT",
                "raw_symbol": symbol,
                "price": price,
                "change_pct": change,
                "liquidity_x": round(quote_vol / 1_000_000, 2),
                "quote_vol": quote_vol,
            })
    else:
        fallback_used = True
        source_used = "CoinGecko (بديل)"
        cg_url = "https://api.coingecko.com/api/v3/coins/markets"
        params = {
            "vs_currency": "usd",
            "order": "volume_desc",
            "per_page": 100,
            "page": 1,
            "price_change_percentage": "24h",
        }
        try:
            res = requests.get(cg_url, params=params, headers=headers, timeout=15)
            res.raise_for_status()
            for c in res.json():
                sym_raw = str(c.get("symbol", "")).upper()
                if not sym_raw or _is_excluded_symbol(sym_raw):
                    continue
                price = float(c.get("current_price") or 0)
                change = float(c.get("price_change_percentage_24h") or 0)
                vol = float(c.get("total_volume") or 0)
                if price <= 0 or vol <= 0:
                    continue
                if change >= 5:
                    up_count += 1
                elif change <= -5:
                    down_count += 1
                else:
                    mid_count += 1
                rows.append({
                    "symbol": f"{sym_raw}/USD",
                    "raw_symbol": sym_raw,
                    "price": price,
                    "change_pct": change,
                    "liquidity_x": round(vol / 1_000_000, 2),
                    "quote_vol": vol,
                })
        except Exception as exc:
            errors.append(f"CoinGecko: {type(exc).__name__}")

    total = max(up_count + down_count + mid_count, 1)
    stats = {
        "up_pct": (up_count / total) * 100,
        "down_pct": (down_count / total) * 100,
        "mid_pct": (mid_count / total) * 100,
        "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "source": source_used,
        "fallback": fallback_used,
        "errors": " | ".join(errors),
    }

    df = pd.DataFrame(rows)
    if df.empty:
        return stats, []
    df = df[df["change_pct"] > 0].sort_values(
        by=["change_pct", "quote_vol"], ascending=[False, False]
    )
    return stats, df.head(limit).to_dict("records")


def format_saqr_telegram_summary(stats, opportunities, asset_label="العملات"):
    fetched_at = html.escape(str(stats.get("fetched_at", "")))
    source = html.escape(str(stats.get("source", "")))
    warn_line = ""
    if stats.get("fallback"):
        err_txt = html.escape(str(stats.get("errors", "")))
        warn_line = f"\n⚠️ تنبيه: تعذر الوصول لـ Binance ({err_txt})"

    lines = [
        f"🦅 <b>ملخص أبو صقر اليومي — فرص السيولة الصاعدة ({html.escape(asset_label)})</b>",
        f"🕒 التحديث: {fetched_at} | المصدر: {source}{warn_line}",
        (
            f"🟢 صاعد: {stats['up_pct']:.1f}% | 🔴 هابط: {stats['down_pct']:.1f}%"
            f" | 🟡 متوسط: {stats['mid_pct']:.1f}%"
        ),
        "━━━━━━━━━━━━━━",
    ]
    for i, coin in enumerate(opportunities, start=1):
        price = float(coin["price"])
        change = float(coin["change_pct"])
        liq = float(coin["liquidity_x"])
        fmt = ".6f" if price < 0.01 else (".4f" if price < 1 else ".2f")
        lines.append(
            f"\n<b>{i}. {html.escape(str(coin['symbol']))}</b>\n"
            f"• السعر الحالي: {price:{fmt}} ({change:+.2f}%)\n"
            f"• السيولة الداخلة: {liq:.2f}x\n"
            f"• 🎯 منطقة الدخول: {price * 0.97:{fmt}} - {price:{fmt}}\n"
            f"• ✅ الهدف الأول (TP1): {price * 1.07:{fmt}}\n"
            f"• ✅ الهدف الثاني (TP2): {price * 1.15:{fmt}}\n"
            f"• 🛑 وقف الخسارة (SL): {price * 0.93:{fmt}}\n"
            "━━━━━━━━━━━━━━"
        )
    return "\n".join(lines)


def _fetch_binance_klines(symbol: str, interval: str = "1h", limit: int = 120):
    sym = _normalize_binance_symbol(symbol, "USDT")
    headers = {"User-Agent": "Mozilla/5.0"}
    urls = [
        ("Binance Futures", f"https://fapi.binance.com/fapi/v1/klines?symbol={sym}&interval={interval}&limit={limit}"),
        ("Binance Vision", f"https://data-api.binance.vision/api/v3/klines?symbol={sym}&interval={interval}&limit={limit}"),
        ("Binance US", f"https://api.binance.us/api/v3/klines?symbol={sym}&interval={interval}&limit={limit}"),
    ]
    for label, url in urls:
        try:
            res = requests.get(url, headers=headers, timeout=10)
            if res.status_code != 200:
                continue
            data = res.json()
            if not isinstance(data, list) or len(data) < 30:
                continue
            df = pd.DataFrame(
                data,
                columns=[
                    "open_time", "Open", "High", "Low", "Close", "Volume",
                    "close_time", "qav", "trades", "tbb", "tbq", "ignore",
                ],
            )
            for col in ("Open", "High", "Low", "Close"):
                df[col] = df[col].astype(float)
            return df, f"{label} ({sym})"
        except Exception:
            continue
    return None, None


def _fetch_coingecko_history(symbol: str):
    base = (
        symbol.upper()
        .replace("/USDT", "")
        .replace("USDT", "")
        .replace("-USD", "")
        .strip()
    )
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        search_res = requests.get(
            "https://api.coingecko.com/api/v3/search",
            params={"query": base},
            headers=headers,
            timeout=10,
        )
        if search_res.status_code != 200:
            return None, None
        coins = search_res.json().get("coins") or []
        if not coins:
            return None, None
        coin_id = coins[0].get("id")
        if not coin_id:
            return None, None

        chart_res = requests.get(
            f"https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart",
            params={"vs_currency": "usd", "days": "30"},
            headers=headers,
            timeout=12,
        )
        if chart_res.status_code != 200:
            return None, None
        prices = chart_res.json().get("prices") or []
        if len(prices) < 30:
            return None, None
        closes = pd.Series([float(p[1]) for p in prices], dtype=float)
        df = pd.DataFrame({
            "Open": closes,
            "High": closes,
            "Low": closes,
            "Close": closes,
        })
        return df, f"CoinGecko ({base})"
    except Exception:
        return None, None


def fetch_asset_history(symbol: str, interval: str = "1h"):
    df, src = _fetch_binance_klines(symbol, interval=interval, limit=120)
    if df is not None:
        return df, src
    df, src = _fetch_coingecko_history(symbol)
    if df is not None:
        return df, src
    if yf is not None:
        try:
            ticker = symbol.upper().replace("/", "-")
            if not ticker.endswith("-USD") and ticker.endswith("USDT"):
                ticker = ticker[:-4] + "-USD"
            hist = yf.Ticker(ticker).history(period="1mo", interval="1h")
            if hist is not None and not hist.empty and len(hist) >= 20:
                return hist, f"Yahoo Finance ({ticker})"
        except Exception:
            pass
    return None, None


def analyze_gemini_image(image: Image.Image, prompt: str) -> str:
    if not GEMINI_API_KEY or genai is None:
        return "يلزم ضبط GEMINI_API_KEY في Secrets وتثبيت حزمة google-genai."
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[image, prompt],
        )
        return resp.text or "لم يتم إرجاع نص من Gemini."
    except Exception as exc:
        return f"تعذر تحليل الصورة: {exc}"


if "cache_bust" not in st.session_state:
    st.session_state.cache_bust = 0
if "is_admin" not in st.session_state:
    st.session_state.is_admin = False

st.title("🦅 أبو صقر لتحليل العملات والأسهم")

tab_visitor, tab_admin, tab_ai = st.tabs([
    "📊 لوحة الزائر والسيولة",
    "🔐 الإدارة وتنبيهات تيليجرام",
    "🖼️ تحليل شارت بالذكاء الاصطناعي",
])

with tab_visitor:
    col_m, col_n, col_btn = st.columns([2, 1, 1])
    with col_m:
        market_mode = st.selectbox(
            "السوق",
            ["futures", "spot"],
            format_func=lambda x: "عقود (Futures)" if x == "futures" else "فوري (Spot)",
        )
    with col_n:
        limit_n = st.number_input("عدد الفرص", min_value=3, max_value=15, value=6)
    with col_btn:
        st.write("")
        if st.button("🔄 تحديث لحظي", use_container_width=True):
            st.session_state.cache_bust += 1
            st.cache_data.clear()

    stats, opps = fetch_liquidity_opportunities(
        limit=int(limit_n),
        market=market_mode,
        cache_bust=st.session_state.cache_bust,
    )
    st.caption(f"🕒 التحديث: {stats['fetched_at']} | المصدر: {stats['source']}")

    c1, c2, c3 = st.columns(3)
    c1.metric("صاعد", f"{stats['up_pct']:.1f}%")
    c2.metric("هابط", f"{stats['down_pct']:.1f}%")
    c3.metric("متوسط", f"{stats['mid_pct']:.1f}%")

    if opps:
        st.dataframe(
            pd.DataFrame(opps)[["symbol", "price", "change_pct", "liquidity_x"]],
            use_container_width=True,
        )
    else:
        st.info("لا توجد فرص صاعدة متاحة حالياً أو تعذر جلب البيانات.")

    st.divider()
    sym_query = st.text_input("بحث سريع عن عملة (مثال: BTC أو HOME)", value="BTC")
        if sym_query:
        df_h, src_h = fetch_asset_history(sym_query)
        if df_h is not None and "Close" in df_h:
            st.caption(f"المصدر: {src_h}")
            st.line_chart(df_h["Close"].tail(100))
        else:
            st.warning("تعذر جلب تاريخ هذه العملة من المصادر المتاحة.")


with tab_admin:
    if not st.session_state.is_admin:
        code = st.text_input("رمز الدخول للإدارة", type="password")
        if st.button("دخول"):
            if code == ADMIN_PASSCODE:
                st.session_state.is_admin = True
                st.rerun()
            else:
                st.error("رمز الدخول غير صحيح.")
    else:
        st.success("تم تسجيل الدخول كمشرف.")
        asset_lbl = "العقود" if market_mode == "futures" else "الفوري"
        if st.button("🔄 تحديث لحظي وإرسال الملخص (تجاوز الكاش)"):
            st.session_state.cache_bust += 1
            st.cache_data.clear()
            st_now, opps_now = fetch_liquidity_opportunities(
                limit=int(limit_n),
                market=market_mode,
                cache_bust=st.session_state.cache_bust,
            )
            msg = format_saqr_telegram_summary(st_now, opps_now, asset_label=asset_lbl)
            ok, info = send_telegram_message(msg)
            (st.success if ok else st.error)(info)

with tab_ai:
    uploaded = st.file_uploader("ارفع صورة الشارت", type=["png", "jpg", "jpeg", "webp"])
    prompt_txt = st.text_area(
        "تعليمات التحليل",
        value="حلل هذا الشارت فنياً: الاتجاه، الدعم والمقاومة، منطقة دخول محتملة، هدف، ووقف خسارة.",
    )
    if uploaded and st.button("تحليل الصورة"):
        img = Image.open(uploaded)
        st.image(img, use_container_width=True)
        with st.spinner("جاري التحليل..."):
            st.markdown(analyze_gemini_image(img, prompt_txt))
