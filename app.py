import streamlit as st
import requests

st.set_page_config(page_title="برنامج ابو صقر", layout="wide")
st.title("🦅 برنامج ابو صقر - تحليل السوق")

def fmt(x):
    if x is None:
        return "-"
    if x >= 100:
        return f"{x:,.2f}"
    if x >= 1:
        return f"{x:,.4f}"
    return f"{x:,.6f}"

def show_levels(price, sup, res):
    e = price
    t1 = e + (res - e) * 0.5
    t2 = res
    s = sup * 0.98
    st.write(f"دخول: {fmt(e)} | هدف1: {fmt(t1)} | هدف2: {fmt(t2)} | وقف: {fmt(s)}")

password = st.text_input("ادخل كلمة السر", type="password")
if password != "almrenis123":
    st.warning("ادخل كلمة السر عشان يفتح البرنامج")
    st.stop()
st.success("تم الدخول - اهلا ابو صقر")

st.warning("💰 للاستفادة الكاملة - الاشتراك مدفوع لتطوير البرنامج")
st.write("ادفع عن طريق Binance ثم ارسل صورة الدفع لأبو صقر على الواتساب")
st.write("Binance UID: 1247446923")
st.write("الاسم في بينانس: Abu Mohammed")
st.info("تنبيه: هذا تحليل تعليمي وليس نصيحة مالية مؤكدة")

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
search = st.text_input("اكتب اسم العملة او رمز السهم")
if st.button("بحث"):
    price = None
    name = search
    sup = None
    res = None
    p = []
    try:
        sid = requests.get(f"https://api.coingecko.com/api/v3/search?query={search}", timeout=10).json()['coins'][0]['id']
        d = requests.get(f"https://api.coingecko.com/api/v3/coins/{sid}/market_chart?vs_currency=usd&days=3&interval=hourly", timeout=10).json()
        p = [x[1] for x in d['prices']]
        price = p[-1]
        name = sid
        sup = min(p)
        res = max(p)
    except:
        try:
            d = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{search}?range=3d&interval=1h", timeout=10).json()['chart']['result'][0]
            p = [x for x in d['indicators']['quote'][0]['close'] if x]
            price = p[-1]
            sup = min(p)
            res = max(p)
        except:
            st.error("ما لقيت هذي العملة او السهم")
    if price:
        signal = "صاعد"
        if price < p[-24]:
            signal = "هابط"
        st.subheader(f"النتيجة: {name} - {signal}")
        e = price
        t1 = e + (res - e) * 0.5
        t2 = res
        s = sup * 0.98
        st.write(f"الدخول: {fmt(e)}")
        st.write(f"الهدف 1: {fmt(t1)}")
        st.write(f"الهدف 2: {fmt(t2)}")
        st.write(f"وقف الخسارة: {fmt(s)}")
        st.write(f"الدعم: {fmt(sup)} | المقاومة: {fmt(res)}")

st.header("🌍 السوق العالمي")
try:
    g = requests.get("https://api.coingecko.com/api/v3/global", timeout=10).json()['data']
    st.metric("القيمة الكلية", f"{round(g['total_market_cap']['usd']/1000000000,1)} مليار $")
    st.metric("سيطرة البيتكوين", f"{round(g['market_cap_percentage']['btc'],1)} %")
except:
    st.write("تعذر تحميل البيانات")

st.header("📈 العملات الصاعدة - مع الدخول والاهداف")
try:
    d = requests.get("https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=50&page=1&price_change_percentage=24h", timeout=10).json()
    for c in d:
        if c['price_change_percentage_24h'] and c['price_change_percentage_24h'] > 3:
            st.write(f"{c['symbol'].upper()} +{round(c['price_change_percentage_24h'],2)}% - السعر {fmt(c['current_price'])}")
            show_levels(c['current_price'], c['low_24h'], c['high_24h'])
except:
    st.write("تعذر تحميل البيانات")

st.header("📉 العملات الهابطة - مع الدخول والاهداف")
try:
    for c in d:
        if c['price_change_percentage_24h'] and c['price_change_percentage_24h'] < -3:
            st.write(f"{c['symbol'].upper()} {round(c['price_change_percentage_24h'],2)}% - السعر {fmt(c['current_price'])}")
            show_levels(c['current_price'], c['low_24h'], c['high_24h'])
except:
    st.write("تعذر تحميل البيانات")

st.header("🐋 تنبيه الحيتان - مع الدخول والاهداف")
try:
    d2 = requests.get("https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=volume_desc&per_page=30&page=1&price_change_percentage=24h", timeout=10).json()
    for c in d2:
        if c['price_change_percentage_24h'] and abs(c['price_change_percentage_24h']) > 5:
            st.write(f"حوت في {c['symbol'].upper()} {round(c['price_change_percentage_24h'],2)}% - السعر {fmt(c['current_price'])}")
            show_levels(c['current_price'], c['low_24h'], c['high_24h'])
except:
    st.write("تعذر تحميل البيانات")

st.header("💲 العملات المنخفضة - اقل من 1 دولار")
try:
    d3 = requests.get("https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=100&page=1&price_change_percentage=24h", timeout=10).json()
    for c in d3:
        if c['current_price'] and c['current_price'] < 1 and c['current_price'] > 0:
            st.write(f"{c['symbol'].upper()} - السعر {fmt(c['current_price'])}")
            show_levels(c['current_price'], c['low_24h'], c['high_24h'])
except:
    st.write("تعذر تحميل البيانات")

st.header("📊 مربع الأسهم السريع")
for t in ["AAPL", "TSLA", "NVDA"]:
    try:
        dd = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=3d&interval=1h", timeout=10).json()['chart']['result'][0]
        pp = [x for x in dd['indicators']['quote'][0]['close'] if x]
        e = pp[-1]
        t1 = e + (max(pp) - e) * 0.5
        t2 = max(pp)
        s = min(pp) * 0.98
        st.write(f"{t}: دخول {fmt(e)} | هدف1 {fmt(t1)} | هدف2 {fmt(t2)} | وقف {fmt(s)}")
    except:
        pass
