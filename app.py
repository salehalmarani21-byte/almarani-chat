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


@st.cache_data(ttl=120)
def fetch_binance_opportunities(limit: int = 6):
  url = "https://api.binance.com/api/v3/ticker/24hr"
  res = requests.get(url, timeout=15)
  res.raise_for_status()
  tickers = res.json()

  rows = []
  up_count = 0
  down_count = 0
  mid_count = 0

  for item in tickers:
    symbol = item.get("symbol", "")
    if not symbol.endswith("USDT"):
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
        "symbol": f"{symbol[:-4]}/USDT",
        "price": price,
        "change_pct": change,
        "liquidity_x": liq_x,
        "quote_vol": quote_vol,
    })

  total = max(up_count + down_count + mid_count, 1)
  stats = {
      "up_pct": (up_count / total) * 100,
      "down_pct": (down_count / total) * 100,
      "mid_pct": (mid_count / total) * 100,
  }

  df = pd.DataFrame(rows)
  if df.empty:
    return stats, []

  df = df[df["change_pct"] > 0].sort_values(
      by=["change_pct", "quote_vol"], ascending=[False, False]
  )
  return stats, df.head(limit).to_dict("records")


def format_saqr_telegram_summary(stats, opportunities, asset_label="العملات"):
  lines = [
      f"🦅 <b>ملخص أبو صقر — فرص السيولة الصاعدة ({html.escape(asset_label)})</b>",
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

    entry_low = price * 0.97
    entry_high = price
    tp1 = price * 1.07
    tp2 = price * 1.15
    sl = price * 0.93

    lines.append(
        f"\n<b>{i}. {html.escape(str(coin['symbol']))}</b>\n"
        f"• السعر الحالي: {price:{fmt}} ({change:+.2f}%)\n"
        f"• السيولة الداخلة: {liq:.2f}x\n"
        f"• 🎯 منطقة الدخول: {entry_low:{fmt}} - {entry_high:{fmt}}\n"
        f"• ✅ الهدف الأول (TP1): {tp1:{fmt}}\n"
        f"• ✅ الهدف الثاني (TP2): {tp2:{fmt}}\n"
        f"• 🛑 وقف الخسارة (SL): {sl:{fmt}}\n"
        "━━━━━━━━━━━━━━"
    )
  return "\n".join(lines)


def analyze_asset(symbol: str, asset_type: str = "crypto"):
  if yf is None:
    return None

  raw = symbol.upper().strip()
  if not raw:
    return None

  if asset_type == "crypto":
    base = raw.replace("/USDT", "").replace("USDT", "").replace("-USD", "")
    ticker = f"{base}-USD"
  else:
    ticker = raw

  df = yf.download(ticker, period="60d", interval="1h", progress=False)
  if df is None or df.empty or len(df) < 50:
    return None

  close = df["Close"].squeeze()
  high = df["High"].squeeze()
  low = df["Low"].squeeze()

  price = float(close.iloc[-1])
  ma20 = float(close.rolling(20).mean().iloc[-1])
  ma50 = float(close.rolling(50).mean().iloc[-1])

  tr = pd.concat(
      [high - low, (high - close.shift()).abs(), (low - close.shift()).abs()],
      axis=1,
  ).max(axis=1)
  atr = float(tr.rolling(14).mean().iloc[-1])
  if atr <= 0:
    atr = price * 0.02

  fmt = ".6f" if price < 0.01 else (".4f" if price < 1 else ".2f")

  if price > ma20 > ma50:
    signal = "🟢 قابلة للشراء (Buy / Long)"
    entry_low, entry_high = price - (0.3 * atr), price
    tp1 = price + (1.5 * atr)
    tp2 = price + (3.0 * atr)
    sl = price - (1.2 * atr)
    move_val = tp1 - price
    move_pct = (move_val / price) * 100
    est_time = "12 إلى 36 ساعة (تقدير حسب الزخم الحالي)"
  elif price < ma20 < ma50:
    signal = "🔴 قابلة للبيع (Sell / Short)"
    entry_low, entry_high = price, price + (0.3 * atr)
    tp1 = price - (1.5 * atr)
    tp2 = price - (3.0 * atr)
    sl = price + (1.2 * atr)
    move_val = price - tp1
    move_pct = (move_val / price) * 100
    est_time = "12 إلى 36 ساعة (تقدير حسب الزخم الحالي)"
  else:
    signal = "🟡 محايدة — يُفضّل انتظار تأكيد الاختراق أو الكسر"
    entry_low, entry_high = price - (0.4 * atr), price + (0.4 * atr)
    tp1 = price + (1.0 * atr)
    tp2 = price + (2.0 * atr)
    sl = price - (1.0 * atr)
    move_val = abs(tp1 - price)
    move_pct = (move_val / price) * 100
    est_time = "غير محدد (حركة عرضية)"

  return {
      "symbol": ticker,
      "price": f"{price:{fmt}}",
      "signal": signal,
      "entry": f"{entry_low:{fmt}} - {entry_high:{fmt}}",
      "tp1": f"{tp1:{fmt}}",
      "tp2": f"{tp2:{fmt}}",
      "sl": f"{sl:{fmt}}",
      "move": f"{move_val:{fmt}} ({move_pct:.2f}%)",
      "est_time": est_time,
  }


def analyze_trade_image(img: Image.Image) -> str:
  if genai is None:
    return "مكتبة google-genai غير مثبتة. أضفها إلى requirements.txt وأعد التشغيل."
  if not GEMINI_API_KEY:
    return "أضف GEMINI_API_KEY داخل Streamlit Secrets لتفعيل تحليل الصور."

  client = genai.Client(api_key=GEMINI_API_KEY)
  prompt = (
      "أنت محلل فني محترف للعملات الرقمية والأسهم. حلل صورة الصفقة المرفوعة"
      " بدقة واذكر:\n"
      "1. نوع الصفقة (شراء/بيع)، السعر الحالي، الدخول، الرافعة إن وجدت،"
      " الربح/الخسارة، ووقف الخسارة.\n"
      "2. تقييم المخاطرة الحالية (خصوصاً القرب من التصفية أو كسر الدعوم).\n"
      "3. خطة عملية واضحة للنجاح وتأمين الربح أو للخروج بأقل الخسائر."
  )
  response = client.models.generate_content(
      model="gemini-2.5-flash",
      contents=[img, prompt],
  )
  return response.text or "لم يتم إرجاع نص من التحليل."


if "subscriptions" not in st.session_state:
  st.session_state.subscriptions = []

st.title("🦅 أبو صقر لتحليل العملات والأسهم")
page = st.sidebar.radio("القسم", ["صفحة الزائر", "صفحة الإدارة"])

if page == "صفحة الزائر":
  st.subheader("🔎 بحث وتحليل عملة أو سهم")
  c1, c2 = st.columns([1, 2])
  with c1:
    asset_mode = st.radio(
        "نوع الأصل", ["عملة رقمية", "سهم"], horizontal=True
    )
  with c2:
    query = st.text_input("الرمز (مثال: BTC أو ETH أو AAPL أو NVDA)", "BTC")

  if st.button("تحليل الأصل الآن"):
    atype = "crypto" if asset_mode == "عملة رقمية" else "stock"
    with st.spinner("جاري تحليل البيانات..."):
      res = analyze_asset(query, atype)
    if res:
      st.info(f"**الإفادة:** {res['signal']}")
      m1, m2, m3, m4 = st.columns(4)
      m1.metric("السعر الحالي", res["price"])
      m2.metric("منطقة الدخول", res["entry"])
      m3.metric("الأهداف (TP1 / TP2)", f"{res['tp1']} | {res['tp2']}")
      m4.metric("وقف الخسارة (SL)", res["sl"])
      st.write(f"**التوقع الرقمي للحركة:** {res['move']}")
      st.write(f"**الوقت المتوقع:** {res['est_time']}")
      st.caption(
          "تنبيه: التقدير الرقمي والزمني مبني على مؤشرات فنية سابقة وليس"
          " توصية استثمارية ملزمة."
      )
    else:
      st.error("تعذر جلب بيانات الرمز. تحقق من كتابته أو أعد المحاولة.")

  st.divider()
  st.subheader("📊 فرص السيولة الصاعدة (عملات)")
  try:
    stats, opps = fetch_binance_opportunities(limit=6)
    s1, s2, s3 = st.columns(3)
    s1.metric("صاعد", f"{stats['up_pct']:.1f}%")
    s2.metric("هابط", f"{stats['down_pct']:.1f}%")
    s3.metric("متوسط", f"{stats['mid_pct']:.1f}%")
    if opps:
      st.dataframe(pd.DataFrame(opps), use_container_width=True)
  except Exception as exc:
    st.warning(f"تعذر تحديث جدول السيولة حالياً: {exc}")

  st.divider()
  st.subheader("📩 طلب اشتراك")
