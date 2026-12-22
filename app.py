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
def fetch_liquidity_opportunities(limit: int = 6):
  endpoints = [
      "https://data-api.binance.vision/api/v3/ticker/24hr",
      "https://api.binance.us/api/v3/ticker/24hr",
      "https://api.binance.com/api/v3/ticker/24hr",
  ]
  tickers = None
  for url in endpoints:
    try:
      res = requests.get(url, timeout=12)
      if res.status_code == 200:
        tickers = res.json()
        break
    except Exception:
      continue

  rows = []
  up_count = down_count = mid_count = 0

  if isinstance(tickers, list) and tickers:
    for item in tickers:
      symbol = item.get("symbol", "")
      if not (symbol.endswith("USDT") or symbol.endswith("USD")):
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
      pair_label = (
          f"{symbol[:-4]}/USDT"
          if symbol.endswith("USDT")
          else f"{symbol[:-3]}/USD"
      )
      rows.append({
          "symbol": pair_label,
          "price": price,
          "change_pct": change,
          "liquidity_x": round(quote_vol / 1_000_000, 2),
          "quote_vol": quote_vol,
      })
  else:
    cg_url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {
        "vs_currency": "usd",
        "order": "volume_desc",
        "per_page": 50,
        "page": 1,
        "price_change_percentage": "24h",
    }
    res = requests.get(cg_url, params=params, timeout=15)
    res.raise_for_status()
    for c in res.json():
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
          "symbol": f"{str(c.get('symbol', '')).upper()}/USD",
          "price": price,
          "change_pct": change,
          "liquidity_x": round(vol / 1_000_000, 2),
          "quote_vol": vol,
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
    tp1, tp2, sl = price + (1.5 * atr), price + (3.0 * atr), price - (1.2 * atr)
    move_val = tp1 - price
    est_time = "12 إلى 36 ساعة (تقدير حسب الزخم الحالي)"
  elif price < ma20 < ma50:
    signal = "🔴 قابلة للبيع (Sell / Short)"
    entry_low, entry_high = price, price + (0.3 * atr)
    tp1, tp2, sl = price - (1.5 * atr), price - (3.0 * atr), price + (1.2 * atr)
    move_val = price - tp1
    est_time = "12 إلى 36 ساعة (تقدير حسب الزخم الحالي)"
  else:
    signal = "🟡 محايدة — يُفضّل انتظار تأكيد الاختراق أو الكسر"
    entry_low, entry_high = price - (0.4 * atr), price + (0.4 * atr)
    tp1, tp2, sl = price + (1.0 * atr), price + (2.0 * atr), price - (1.0 * atr)
    move_val = abs(tp1 - price)
    est_time = "غير محدد (حركة عرضية)"

  move_pct = (move_val / price) * 100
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

default_page = (
    "صفحة الإدارة"
    if str(st.query_params.get("admin", "")).lower() in ("1", "true", "yes")
    else "صفحة الزائر"
)
page = st.radio(
    "القسم",
    ["صفحة الزائر", "صفحة الإدارة"],
    index=0 if default_page == "صفحة الزائر" else 1,
    horizontal=True,
    key="main_nav",
)
st.sidebar.radio(
    "القسم (القائمة الجانبية)",
    ["صفحة الزائر", "صفحة الإدارة"],
    index=0 if page == "صفحة الزائر" else 1,
    disabled=True,
)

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
    stats, opps = fetch_liquidity_opportunities(limit=6)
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
  with st.form("sub_form"):
    name = st.text_input("الاسم")
    contact = st.text_input("رقم التواصل أو تيليجرام")
    notes = st.text_area("ملاحظات")
    submitted = st.form_submit_button("إرسال طلب الاشتراك")
    if submitted and name and contact:
      record = {
          "name": name,
          "contact": contact,
          "notes": notes,
          "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
          "status": "قيد المراجعة",
      }
      st.session_state.subscriptions.append(record)
      msg = (
          f"📌 <b>طلب اشتراك #{len(st.session_state.subscriptions)}</b>\n"
          f"الاسم: {html.escape(name)}\n"
          f"التواصل: {html.escape(contact)}\n"
          f"ملاحظات: {html.escape(notes)}\n"
          f"التاريخ: {record['date']}"
      )
      ok, info = send_telegram_message(msg)
      if ok:
        st.success("تم تسجيل الطلب وإرسال إشعار لتيليجرام.")
      else:
        st.warning(f"تم تسجيل الطلب محلياً، لكن: {info}")

else:
  st.subheader("🔐 دخول الإدارة")
  code = st.text_input("أدخل كلمة السر", type="password")
  if code != ADMIN_PASSCODE:
    st.info("أدخل كلمة السر الصحيحة لفتح لوحة الإدارة.")
    st.stop()

  st.success("تم الدخول إلى لوحة الإدارة.")

  st.subheader("📤 إرسال إشعار تيليجرام منسق")
  if st.button("إرسال ملخص السوق والفرص الآن"):
    try:
      stats, opps = fetch_liquidity_opportunities(limit=5)
      msg = format_saqr_telegram_summary(stats, opps, "العملات")
      ok, info = send_telegram_message(msg)
      if ok:
        st.success(info)
      else:
        st.error(info)
    except Exception as exc:
      st.error(f"تعذر تجهيز الإشعار: {exc}")

  st.divider()
  st.subheader("📸 تحليل صور الصفقات وإيجاد الحلول")
  uploaded = st.file_uploader(
      "ارفع صورة الصفقة", type=["png", "jpg", "jpeg"]
  )
  if uploaded is not None:
    img = Image.open(uploaded)
    st.image(img, caption="صورة الصفقة", use_container_width=True)
    if st.button("تحليل الصفقة الآن"):
      with st.spinner("جاري تحليل الصورة..."):
        analysis = analyze_trade_image(img)
      st.markdown(analysis)

  st.divider()
  st.subheader("📋 طلبات الاشتراك")
  if st.session_state.subscriptions:
    st.dataframe(
        pd.DataFrame(st.session_state.subscriptions), use_container_width=True
    )
  else:
    st.caption("لا توجد طلبات اشتراك مسجلة في الجلسة الحالية.")
