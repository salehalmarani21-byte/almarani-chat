import time
import requests
import pandas as pd
import yfinance as yf
from datetime import datetime
from zoneinfo import ZoneInfo

# ================== إعدادات المستخدم ==================
TELEGRAM_TOKEN = "8915040299:AAFJDEMj3msS62T_qcBQEONBPtl78FEL-cI"
TELEGRAM_CHAT_ID = "8980683652"

RUN_CONTINUOUS = True
SCAN_INTERVAL = 30          # تحديث لحظي كل 30 ثانية
ALERT_COOLDOWN_SEC = 1800   # منع تكرار نفس التنبيه خلال 30 دقيقة (إلا بتحرك سعري 2%+)
LIVE_UPDATE_EVERY = 300     # ملخص لحظي كل 5 دقائق (0 لإيقافه)

# ================== قوائم المراقبة ==================
CRYPTO_PER_PAGE = 100
STOCK_WATCHLIST = ["AAPL", "MSFT", "NVDA", "TSLA", "AMD", "META", "AMZN"]

# ================== شروط اكتشاف السيولة والصعود ==================
CRYPTO_VOL_MULTIPLIER = 2.0
CRYPTO_MIN_CHANGE_24H = 5.0
STOCK_VOL_MULTIPLIER = 2.0
STOCK_MIN_CHANGE_PCT = 1.0

# ================== إعدادات خطة الصفقة ==================
ENTRY_PULLBACK_PCT = 0.015  # منطقة الدخول: من السعر الحالي إلى -1.5%
STOP_LOSS_PCT = 0.04        # وقف الخسارة: -4%
TP1_PCT = 0.05              # الهدف الأول: +5%
TP2_PCT = 0.10              # الهدف الثاني: +10%
# ========================================================

last_alert_time = {}
last_alert_price = {}
market_open_notified_date = None
last_live_summary_time = 0


def send_telegram(text: str) -> bool:
    token = (TELEGRAM_TOKEN or "").strip()
    chat_id = (TELEGRAM_CHAT_ID or "").strip()
    if not token or not chat_id:
        print("[تنبيه] بيانات تيليجرام ناقصة.")
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        r = requests.post(
            url,
            data={"chat_id": chat_id, "text": text},
            timeout=12,
        )
        if r.status_code != 200:
            print(f"[خطأ تيليجرام] {r.status_code}: {r.text}")
            return False
        return True
    except Exception as e:
        print(f"[استثناء تيليجرام] {e}")
        return False


def build_trade_plan(price: float):
    entry_low = price * (1 - ENTRY_PULLBACK_PCT)
    entry_high = price
    stop_loss = price * (1 - STOP_LOSS_PCT)
    tp1 = price * (1 + TP1_PCT)
    tp2 = price * (1 + TP2_PCT)
    return entry_low, entry_high, stop_loss, tp1, tp2


def format_signal(asset_type: str, symbol: str, price: float, change_pct: float, vol_ratio: float):
    entry_low, entry_high, sl, tp1, tp2 = build_trade_plan(price)
    return (
        f"🚀 فرصة صاعدة ({asset_type})\n"
        f"الرمز: {symbol}\n"
        f"السعر اللحظي: {price:.4f}\n"
        f"التغير: {change_pct:+.2f}% | مضاعف السيولة: {vol_ratio:.2f}x\n"
        f"منطقة الدخول: {entry_low:.4f} - {entry_high:.4f}\n"
        f"الوقف (SL): {sl:.4f}\n"
        f"الهدف 1 (TP1): {tp1:.4f}\n"
        f"الهدف 2 (TP2): {tp2:.4f}"
    )


def check_us_market_open():
    global market_open_notified_date
    ny_now = datetime.now(ZoneInfo("America/New_York"))
    today_str = ny_now.strftime("%Y-%m-%d")
    if ny_now.weekday() < 5 and (ny_now.hour > 9 or (ny_now.hour == 9 and ny_now.minute >= 30)):
        if market_open_notified_date != today_str:
            market_open_notified_date = today_str
            send_telegram(
                f"🔔 تم افتتاح السوق الأمريكي ({today_str} - 09:30 ET)\n"
                f"بدء الرصد اللحظي للأسهم والعملات الصاعدة..."
            )


def fetch_crypto_movers():
    signals = []
    url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {
        "vs_currency": "usd",
        "order": "volume_desc",
        "per_page": CRYPTO_PER_PAGE,
        "page": 1,
        "sparkline": False,
    }
    try:
        r = requests.get(url, params=params, timeout=15)
        if r.status_code != 200:
            return signals
        for coin in r.json():
            price = coin.get("current_price") or 0
            change_24h = coin.get("price_change_percentage_24h") or 0
            vol = coin.get("total_volume") or 0
            mcap = coin.get("market_cap") or 1
            vol_ratio = vol / max(mcap * 0.05, 1)
            if price > 0 and change_24h >= CRYPTO_MIN_CHANGE_24H and vol_ratio >= CRYPTO_VOL_MULTIPLIER:
                signals.append({
                    "type": "عملة رقمية",
                    "symbol": coin.get("symbol", "").upper() + "/USDT",
                    "price": float(price),
                    "change": float(change_24h),
                    "vol_ratio": float(vol_ratio),
                })
    except Exception as e:
        print(f"[خطأ كريبتو] {e}")
    return signals


def fetch_stock_movers():
    signals = []
    for sym in STOCK_WATCHLIST:
        try:
            df = yf.download(sym, period="5d", interval="15m", progress=False, auto_adjust=True)
            if df is None or df.empty or len(df) < 10:
                continue
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            close_series = df["Close"].dropna()
            vol_series = df["Volume"].dropna()
            if len(close_series) < 2:
                continue

            price = float(close_series.iloc[-1])
            prev_close = float(close_series.iloc[0])
            change_pct = ((price - prev_close) / prev_close) * 100 if prev_close else 0.0

            avg_vol = float(vol_series.iloc[:-1].mean()) if len(vol_series) > 1 else 1.0
            last_vol = float(vol_series.iloc[-1])
            vol_ratio = (last_vol / avg_vol) if avg_vol > 0 else 1.0

            if change_pct >= STOCK_MIN_CHANGE_PCT and vol_ratio >= STOCK_VOL_MULTIPLIER:
                signals.append({
                    "type": "سهم",
                    "symbol": sym,
                    "price": price,
                    "change": change_pct,
                    "vol_ratio": vol_ratio,
                })
        except Exception as e:
            print(f"[خطأ سهم {sym}] {e}")
    return signals


def should_alert(symbol: str, price: float, now_ts: float) -> bool:
    prev_t = last_alert_time.get(symbol, 0)
    prev_p = last_alert_price.get(symbol, price)
    price_jump = abs(price - prev_p) / max(prev_p, 1e-9) >= 0.02
    if (now_ts - prev_t) >= ALERT_COOLDOWN_SEC or price_jump:
        last_alert_time[symbol] = now_ts
        last_alert_price[symbol] = price
        return True
    return False


def scan_once():
    global last_live_summary_time
    now_ts = time.time()
    check_us_market_open()

    crypto_signals = fetch_crypto_movers()
    stock_signals = fetch_stock_movers()
    all_signals = stock_signals + crypto_signals

    print(f"[{datetime.now().strftime('%H:%M:%S')}] فحص لحظي: أسهم={len(stock_signals)} | عملات={len(crypto_signals)}")

    for sig in all_signals:
        if should_alert(sig["symbol"], sig["price"], now_ts):
            send_telegram(format_signal(sig["type"], sig["symbol"], sig["price"], sig["change"], sig["vol_ratio"]))

    if LIVE_UPDATE_EVERY > 0 and (now_ts - last_live_summary_time) >= LIVE_UPDATE_EVERY:
        last_live_summary_time = now_ts
        top_sorted = sorted(all_signals, key=lambda x: x["change"], reverse=True)[:5]
        if top_sorted:
            lines = ["📊 تحديث لحظي لأقوى الصاعدين:"]
            for s in top_sorted:
                e_low, e_high, sl, tp1, tp2 = build_trade_plan(s["price"])
                lines.append(
                    f"• {s['symbol']} ({s['change']:+.2f}%) | دخول: {e_low:.4f}-{e_high:.4f} | وقف: {sl:.4f} | TP1: {tp1:.4f} | TP2: {tp2:.4f}"
                )
            send_telegram("\n".join(lines))


send_telegram("✅ تم تشغيل الراصد اللحظي للأسهم والعملات بنجاح.")

while True:
    scan_once()
    if not RUN_CONTINUOUS:
        break
    time.sleep(SCAN_INTERVAL)
