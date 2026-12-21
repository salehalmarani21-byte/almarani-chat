import json
import os
from datetime import datetime
import requests
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="أبو صقر لتحليل العملات الرقمية",
    page_icon="🦅",
    layout="wide",
)

# ================== إعدادات الأمان وتيليجرام ==================
DEFAULT_TOKEN = "8915040299:AAFJDEMj3msS62T_qcBQEONBPtl78FEL-cI"
DEFAULT_CHAT_ID = "8980683652"
DEFAULT_ADMIN_CODE = "saqr2026"
SUBSCRIPTIONS_FILE = "subscriptions_log.json"


def get_secret(key: str, default: str = "") -> str:
    try:
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return default.strip()


TELEGRAM_TOKEN = get_secret("TELEGRAM_TOKEN", DEFAULT_TOKEN)
TELEGRAM_CHAT_ID = get_secret("TELEGRAM_CHAT_ID", DEFAULT_CHAT_ID)
ADMIN_CODE = get_secret("ADMIN_PASSCODE", DEFAULT_ADMIN_CODE)


def send_telegram(text: str) -> tuple[bool, str]:
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        return False, "بيانات تيليجرام غير مضبوطة."
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    try:
        r = requests.post(
            url,
            data={"chat_id": TELEGRAM_CHAT_ID, "text": text},
            timeout=12,
        )
        if r.status_code == 200:
            return True, "تم الإرسال إلى تيليجرام بنجاح."
        return False, f"فشل الإرسال ({r.status_code}): {r.text}"
    except Exception as e:
        return False, f"حدث خطأ أثناء الإرسال: {e}"


# ================== إدارة سجل طلبات الاشتراك ==================
def load_subscriptions() -> list[dict]:
    if not os.path.exists(SUBSCRIPTIONS_FILE):
        return []
    try:
        with open(SUBSCRIPTIONS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def save_subscriptions(records: list[dict]) -> None:
    try:
        with open(SUBSCRIPTIONS_FILE, "w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def add_subscription(full_name: str, contact: str, notes: str) -> dict:
    records = load_subscriptions()
    next_id = (max([r.get("id", 0) for r in records]) + 1) if records else 1
    entry = {
        "id": next_id,
        "الاسم": full_name.strip(),
        "التواصل": contact.strip(),
        "ملاحظات": notes.strip() or "لا يوجد",
        "الحالة": "قيد المراجعة",
        "التاريخ": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    records.append(entry)
    save_subscriptions(records)
    return entry


# ================== جلب بيانات السوق ==================
@st.cache_data(ttl=120)
def fetch_markets_data(per_page: int = 100) -> list[dict]:
    url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {
        "vs_currency": "usd",
        "order": "volume_desc",
        "per_page": per_page,
        "page": 1,
        "sparkline": False,
    }
    try:
        r = requests.get(url, params=params, timeout=15)
        if r.status_code != 200:
            return []
        return r.json()
    except Exception:
        return []


def compute_market_sentiment(coins: list[dict]) -> dict:
    if not coins:
        return {"up": 0.0, "down": 0.0, "mid": 0.0, "label": "متوسط", "color": "#EAB308"}

    up_count = down_count = mid_count = total = 0
    for c in coins:
        chg = c.get("price_change_percentage_24h")
        if chg is None:
            continue
        total += 1
        if chg >= 3.0:
            up_count += 1
        elif chg <= -3.0:
            down_count += 1
        else:
            mid_count += 1

    if total == 0:
        return {"up": 0.0, "down": 0.0, "mid": 0.0, "label": "متوسط", "color": "#EAB308"}

    up_pct = (up_count / total) * 100
    down_pct = (down_count / total) * 100
    mid_pct = (mid_count / total) * 100

    if up_pct >= down_pct and up_pct >= mid_pct:
        label, color = "صاعد", "#16A34A"
    elif down_pct >= up_pct and down_pct >= mid_pct:
        label, color = "هابط", "#DC2626"
    else:
        label, color = "متوسط", "#EAB308"

    return {"up": up_pct, "down": down_pct, "mid": mid_pct, "label": label, "color": color}


def build_trade_plan(price: float, is_bullish: bool):
    if is_bullish:
        return "صاعدة 🟢", price * 0.985, price, price * 0.96, price * 1.05, price * 1.10
    return "هابطة 🔴", price, price * 1.015, price * 1.04, price * 0.95, price * 0.90


def find_coin(query: str, coins: list[dict]):
    q = (query or "").strip().lower().replace("/usdt", "").replace("usdt", "")
    if not q:
        return None
    for c in coins:
        sym = str(c.get("symbol", "")).lower()
        name = str(c.get("name", "")).lower()
        cid = str(c.get("id", "")).lower()
        if q == sym or q == cid or q in name:
            return c
    return None


# ================== حالة الجلسة ==================
if "admin_approved" not in st.session_state:
    st.session_state.admin_approved = False

# ================== التنقل بين الصفحتين ==================
st.sidebar.title("التنقل")
page = st.sidebar.radio("اختر الصفحة:", ["صفحة الزائر", "صفحة الإدارة (محمية)"])

coins = fetch_markets_data(100)
sentiment = compute_market_sentiment(coins)

# =========================================================
# الصفحة 1: صفحة الزائر (مفتوحة)
# =========================================================
if page == "صفحة الزائر":
    st.markdown(
        """
        <div style="text-align:center; padding:14px; border-radius:12px; background:#111827; color:#F9FAFB; margin-bottom:14px;">
            <h1 style="margin:0; font-size:30px;">🦅 أبو صقر لتحليل العملات الرقمية</h1>
            <p style="margin:6px 0 0; color:#9CA3AF;">تحليل فوري لحالة السوق، فحص العملات، وطلبات الاشتراك</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            f"""
            <div style="background:#052e16; border:2px solid #16A34A; border-radius:10px; padding:14px; text-align:center;">
                <div style="color:#86efac; font-size:16px;">السوق صاعد</div>
                <div style="color:#22c55e; font-size:28px; font-weight:bold;">{sentiment['up']:.1f}%</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f"""
            <div style="background:#450a0a; border:2px solid #DC2626; border-radius:10px; padding:14px; text-align:center;">
                <div style="color:#fca5a5; font-size:16px;">السوق هابط</div>
                <div style="color:#ef4444; font-size:28px; font-weight:bold;">{sentiment['down']:.1f}%</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            f"""
            <div style="background:#422006; border:2px solid #EAB308; border-radius:10px; padding:14px; text-align:center;">
                <div style="color:#fde047; font-size:16px;">متوسط / عرضي</div>
                <div style="color:#facc15; font-size:28px; font-weight:bold;">{sentiment['mid']:.1f}%</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown(
        f"<p style='text-align:center; margin-top:10px;'>الحالة العامة الحالية: <b style='color:{sentiment['color']};'>{sentiment['label']}</b></p>",
        unsafe_allow_html=True,
    )

    st.divider()

    st.subheader("🔎 البحث عن عملة وتحليلها")
    search_query = st.text_input("اكتب رمز العملة أو اسمها (مثال: BTC, ETH, SOL, ADA)")
    if search_query:
        coin = find_coin(search_query, coins)
        if not coin:
            st.warning("لم يتم العثور على العملة ضمن أول 100 عملة. جرّب رمزاً آخر.")
        else:
            price = float(coin.get("current_price") or 0)
            chg_24h = float(coin.get("price_change_percentage_24h") or 0)
            vol = float(coin.get("total_volume") or 0)
            direction, e_low, e_high, sl, tp1, tp2 = build_trade_plan(price, chg_24h >= 0)

            st.success(f"{coin.get('name')} ({str(coin.get('symbol', '')).upper()}/USDT) — الاتجاه: {direction}")
            m1, m2, m3 = st.columns(3)
            m1.metric("السعر الحالي", f"${price:,.4f}")
            m2.metric("التغير 24 ساعة", f"{chg_24h:+.2f}%")
            m3.metric("حجم التداول 24 ساعة", f"${vol:,.0f}")

            st.write(f"**منطقة الدخول:** `{e_low:.4f}` - `{e_high:.4f}`")
            st.write(f"**وقف الخسارة (SL):** `{sl:.4f}`")
            st.write(f"**الهدف الأول (TP1):** `{tp1:.4f}` | **الهدف الثاني (TP2):** `{tp2:.4f}`")

            if st.button("📩 إرسال تحليل هذه العملة إلى تيليجرام (عند الطلب)"):
                msg = (
                    f"🦅 تحليل {coin.get('name')} ({str(coin.get('symbol', '')).upper()}/USDT)\n"
                    f"الاتجاه: {direction}\n"
                    f"السعر: {price:.4f} ({chg_24h:+.2f}%)\n"
                    f"الدخول: {e_low:.4f} - {e_high:.4f}\n"
                    f"SL: {sl:.4f} | TP1: {tp1:.4f} | TP2: {tp2:.4f}"
                )
                ok, info = send_telegram(msg)
                st.toast(info) if ok else st.error(info)

    st.divider()

    st.subheader("📝 طلب الاشتراك في البرنامج")
    with st.form("subscription_form", clear_on_submit=True):
        full_name = st.text_input("الاسم الكامل")
        telegram_user = st.text_input("معرف تيليجرام أو رقم التواصل")
        notes = st.text_area("ملاحظات (اختياري)")
        submitted = st.form_submit_button("إرسال طلب الاشتراك")

        if submitted:
            if not full_name.strip() or not telegram_user.strip():
                st.error("يرجى إدخال الاسم ووسيلة التواصل.")
            else:
                saved = add_subscription(full_name, telegram_user, notes)
                req_msg = (
                    f"📥 طلب اشتراك جديد #{saved['id']} - أبو صقر\n"
                    f"الاسم: {saved['الاسم']}\n"
                    f"التواصل: {saved['التواصل']}\n"
                    f"ملاحظات: {saved['ملاحظات']}\n"
                    f"التاريخ: {saved['التاريخ']}"
                )
                ok, info = send_telegram(req_msg)
                if ok:
                    st.success("تم تسجيل طلبك وإرساله إلى تيليجرام بنجاح.")
                else:
                    st.warning(f"تم حفظ الطلب في السجل، لكن تعذر إرساله لتيليجرام: {info}")

# =========================================================
# الصفحة 2: صفحة الإدارة (محمية بموافقتك / رمزك السري)
# =========================================================
else:
    st.header("🔐 صفحة الإدارة ونقاط البرنامج")

    if not st.session_state.admin_approved:
        code_input = st.text_input("أدخل رمز الموافقة للدخول:", type="password")
        if st.button("تأكيد الدخول"):
            if code_input == ADMIN_CODE:
                st.session_state.admin_approved = True
                st.rerun()
            else:
                st.error("الرمز غير صحيح. لا يُسمح بالدخول إلا بموافقتك.")
        st.stop()

    col_top1, col_top2 = st.columns([3, 1])
    with col_top1:
        st.success("تم التحقق — أنت الآن في لوحة نقاط البرنامج.")
    with col_top2:
        if st.button("قفل الصفحة"):
            st.session_state.admin_approved = False
            st.rerun()

    st.subheader("📋 سجل طلبات الاشتراك")
    records = load_subscriptions()
    if records:
        st.dataframe(pd.DataFrame(records), use_container_width=True)

        ids = [r["id"] for r in records]
        selected_id = st.selectbox("اختر رقم الطلب لتحديث حالته:", ids)
        new_status = st.selectbox("الحالة الجديدة:", ["قيد المراجعة", "مقبول", "مرفوض"])

        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("حفظ الحالة"):
                for r in records:
                    if r["id"] == selected_id:
                        r["الحالة"] = new_status
                save_subscriptions(records)
                st.success("تم تحديث حالة الطلب.")
                st.rerun()
        with col_b:
            if st.button("إرسال تفاصيل الطلب لتيليجرام (عند الطلب)"):
                target = next((r for r in records if r["id"] == selected_id), None)
                if target:
                    msg = (
                        f"📌 متابعة طلب اشتراك #{target['id']}\n"
                        f"الاسم: {target['الاسم']}\n"
                        f"التواصل: {target['التواصل']}\n"
                        f"الحالة: {target['الحالة']}"
                    )
                    ok, info = send_telegram(msg)
                    st.success(info) if ok else st.error(info)
    else:
        st.info("لا توجد طلبات اشتراك مسجلة حتى الآن.")

    st.divider()

    st.subheader("⚙️ نقاط التحكم والفرص")
    min_change = st.slider("الحد الأدنى للصعود خلال 24 ساعة (%)", 1.0, 30.0, 5.0, 0.5)
    vol_mult = st.slider("مضاعف السيولة المطلوب", 1.0, 5.0, 2.0, 0.25)

    filtered = []
    for c in coins:
        price = float(c.get("current_price") or 0)
        chg = float(c.get("price_change_percentage_24h") or 0)
        vol = float(c.get("total_volume") or 0)
        mcap = float(c.get("market_cap") or 1)
        ratio = vol / max(mcap * 0.05, 1)
        if price > 0 and chg >= min_change and ratio >= vol_mult:
            filtered.append({
                "العملة": f"{str(c.get('symbol', '')).upper()}/USDT",
                "السعر": round(price, 4),
                "التغير %": round(chg, 2),
                "مضاعف السيولة": round(ratio, 2),
            })

    if filtered:
        st.dataframe(pd.DataFrame(filtered), use_container_width=True)
    else:
        st.info("لا توجد عملات مطابقة للشروط الحالية.")

    st.subheader("📤 إرسال إشعار تيليجرام عند الطلب")
    if st.button("إرسال ملخص السوق والفرص الآن"):
        lines = [
            "🦅 ملخص أبو صقر (عند الطلب):",
            f"صاعد: {sentiment['up']:.1f}% | هابط: {sentiment['down']:.1f}% | متوسط: {sentiment['mid']:.1f}%",
        ]
        for row in filtered[:5]:
            lines.append(
                f"• {row['العملة']}: {row['السعر']} ({row['التغير %']:+.2f}%) | سيولة {row['مضاعف السيولة']}x"
            )
        ok, info = send_telegram("\n".join(lines))
        st.success(info) if ok else st.error(info)
