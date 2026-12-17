import streamlit as st
import requests

st.set_page_config(page_title="برنامج ابو صقر", layout="wide")
st.title("🦅 برنامج ابو صقر - تحليل السوق")

def fmt(x):
    if x is None: return "-"
    if x >= 100: return f"{x:,.2f}"
    elif x >= 1: return f"{x:,.4f}"
    else: return f"{x:,.6f}"

def levels(price, sup, res):
    entry = price
    target1 = entry + (res - entry) * 0.5
    target2 = res
    stop = sup * 0.98
    return entry, target1, target2, stop

def show_levels(price, sup, res):
    e, t1, t2, s = levels(price, sup, res)
    st.write(f"🎯 دخول: {fmt(e)} | 🎯 هدف1: {fmt(t1)} | 🎯 هدف2: {fmt(t2)} | 🛑 وقف: {fmt(s)}")

password = st.text_input("ادخل كلمة السر", type="password")
if password != "almrenis123":
    st.warning("ادخل كلمة السر عشان يفتح البرنامج")
    st.stop()
st.success("تم الدخول - اهلا ابو صقر")

st.warning("💰 للاستفادة الكاملة - الاشتراك مدفوع لتطوير البرنامج")
st.write("ادفع عن طريق Binance ثم ارسل صورة الدفع لأبو صقر على الواتساب")
st.write("Binance UID: 1247446923")
st.write("الاسم في بينانس: Abu Mohammed")
st.info("تنبيه: هذا تحليل تعليمي وليس نصيحة مالية مؤكدة، التداول فيه مخاطرة.")

st.header("💬 الدردشة المراني")
if "messages" not in st.session_state:
    st.session_state.messages = []
for m in st.session_state.messages:
    st.write(f"{m['role']}: {m['text']}")
msg = st.text_input("اكتب رسائلك هنا...")
if st.button("إرسال"):
    if msg:
        st.session_state.messages.append({"role": "أنت", "text": msg})
        st.session_state.messages.append({"role": "البوت", "text": f"وصلتني رسالتك: {msg}"})
        st.rerun()

st.header("🔍 مربع البحث - اي سهم او عملة")
search = st.text_input("اكتب اسم العملة او رمز السهم (مثلا: bitcoin او AAPL)")
if st.button("بحث"):
    price = None
    name = search
    sup = None
    res = None
    try:
        sid = requests.get(f"https://api.coingecko.com/api/v3/search?query={search}", timeout=10).json()['coins'][0]['id']
        d = requests.get(f"https://api.coingecko.com/api/v3/coins/{sid}/market_chart?vs_currency=usd&days=3&interval=hourly", timeout=10).json()
        p = [x[1] for x in d['prices']]
        price = p[-1]; name = sid; sup = min(p); res = max(p)
    except:
        try:
            d = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{search}?range=3d&interval=1h", timeout=10).json()['chart']['result'][0]
            p = [x for x in d['indicators']['quote'][0]['close'] if x]
            price = p[-1]; sup = min(p); res = max(p)
        except:
            st.error("ما لقيت هذي العملة او السهم")
    if price:
        signal = "صاعد 📈" if price > p[-24] else "هابط 📉"
        st.subheader(f"النتيجة: {name} - {signal}")
        c1, c2, c3, c4 = st.columns(4)
        e, t1, t2, s = levels(price, sup, res)
        c1.metric("🎯 الدخول", fmt(e))
        c2.metric("🎯 الهدف 1", fmt(t1))
        c3.metric("🎯 الهدف 2", fmt(t2))
        c4.metric("🛑 وقف الخسارة", fmt(s))
        st.write(f"📍 الدعم: {fmt(sup)} | 📍 المقاومة: {fmt(res)}")

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.header("🌍 السوق العالمي")
    try:
        g = requests.get("https://api.coingecko.com/api/v3/global", timeout=10).json()['data']
        st.metric("القيمة الكلية", f"{round(g['total_market_cap']['usd']/1000000000,1)} مليار $")
        st.metric("سيطرة البيتكوين", f"{round(g['market_cap_percentage']['btc'],1)} %")
    except:
        st.write("تعذر تحميل البيانات")

with col2:
    st.header("📈 العملات الصاعدة - مع الدخول والاهداف")
    try:
        d = requests.get("https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=50&page=1&price_change_percentage=24h", timeout=10).json()
        for c in d:
            if c['price_change_percentage_24h'] and c['price_change_percentage_24h'] > 3:
                st.write(f"**{c['symbol'].upper()}** +{round(c['price_change_percentage_24h'],2)}% - السعر {fmt(c['current_price'])}")
                show_levels(c['current_price'], c['low_24h'], c['high_24h'])
    except:
        st.write("تعذر تحميل البيانات")

with col
