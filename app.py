import streamlit as st
import requests

st.set_page_config(page_title="برنامج ابو صقر", layout="wide")
st.title("🦅 برنامج ابو صقر - تحليل السوق")

password = st.text_input("ادخل كلمة السر", type="password")
if password != "almrenis123":
    st.warning("ادخل كلمة السر عشان يفتح البرنامج")
    st.stop()
st.success("تم الدخول - اهلا ابو صقر")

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
    try:
        sid = requests.get(f"https://api.coingecko.com/api/v3/search?query={search}", timeout=10).json()['coins'][0]['id']
        d = requests.get(f"https://api.coingecko.com/api/v3/coins/{sid}/market_chart?vs_currency=usd&days=3&interval=hourly", timeout=10).json()
        p = [x[1] for x in d['prices']]
        st.write(f"العملة: {sid} | السعر: {p[-1]} | الاشارة: {'صاعد 📈' if p[-1]>p[-24] else 'هابط 📉'} | الدعم: {min(p)} | المقاومة: {max(p)}")
    except:
        try:
            d = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{search}?range=3d&interval=1h", timeout=10).json()['chart']['result'][0]
            p = [x for x in d['indicators']['quote'][0]['close'] if x]
            st.write(f"السهم: {search} | السعر: {p[-1]} | الاشارة: {'صاعد 📈' if p[-1]>p[-24] else 'هابط 📉'}")
        except:
            st.error("ما لقيت هذي العملة او السهم، جرب اسم ثاني")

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
    st.header("📈 العملات الصاعدة")
    try:
        d = requests.get("https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=50&page=1&price_change_percentage=24h", timeout=10).json()
        for c in d:
            if c['price_change_percentage_24h'] and c['price_change_percentage_24h'] > 3:
                st.write(f"{c['symbol'].upper()} +{round(c['price_change_percentage_24h'],2)}%")
    except:
        st.write("تعذر تحميل البيانات")

with col3:
    st.header("📉 العملات الهابطة")
    try:
        for c in d:
            if c['price_change_percentage_24h'] and c['price_change_percentage_24h'] < -3:
                st.write(f"{c['symbol'].upper()} {round(c['price_change_percentage_24h'],2)}%")
    except:
        st.write("تعذر تحميل البيانات")

with col4:
    st.header("🐋 تنبيه الحيتان")
    try:
        d2 = requests.get("https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=volume_desc&per_page=30&page=1&price_change_percentage=24h", timeout=10).json()
        for c in d2:
            if c['price_change_percentage_24h'] and abs(c['price_change_percentage_24h']) > 5:
                st.write(f"حوت في {c['symbol'].upper()} {round(c['price_change_percentage_24h'],2)}%")
    except:
        st.write("تعذر تحميل البيانات")

st.header("📊 مربع الأسهم السريع")
for t in ["AAPL", "TSLA", "NVDA"]:
    try:
        dd = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=3d&interval=1h", timeout=10).json()['chart']['result'][0]
        pp = [x for x in dd['indicators']['quote'][0]['close'] if x]
        st.write(f"{t}: {pp[-1]} - {'صاعد' if pp[-1]>pp[-24] else 'هابط'}")
    except:
        pass
