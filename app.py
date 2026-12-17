import streamlit as st
import requests
import pandas as pd
st.set_page_config(page_title="برنامج ابو صقر", layout="wide")
if "visitors" not in st.session_state:
    st.session_state.visitors = 1
    st.session_state.requests = 0
else:
    st.session_state.visitors = st.session_state.visitors + 1
btc_dom = 50
try:
    g = requests.get("https://api.coingecko.com/api/v3/global", timeout=10).json()['data']
    btc_dom = g['market_cap_percentage']['btc']
except Exception:
    btc_dom = 50
if btc_dom > 52:
    color = "green"
    txt = "السوق صاعد - السوق قوي"
elif btc_dom < 48:
    color = "red"
    txt = "السوق هابط - انتظر"
else:
    color = "#FFC107"
    txt = "السوق متوسط / ضعيف"
st.markdown(f"<div style='background:{color};padding:12px;text-align:center;color:white;font-size:20px;border-radius:10px'>{txt} | سيطرة البيتكوين: {round(btc_dom,1)}%</div>", unsafe_allow_html=True)
st.title("برنامج ابو صقر")
st.sidebar.header("الدخول")
password = st.sidebar.text_input("كلمة السر للمدير", type="password")
is_admin = False
if password == "almrenis123":
    is_admin = True
if is_admin:
    st.sidebar.success("اهلا ابو صقر - صفحة المدير")
    st.sidebar.metric("عدد الزوار", st.session_state.visitors)
    st.sidebar.metric("عدد الطلبات", st.session_state.requests)
else:
    st.sidebar.write("انت زائر")
    if st.sidebar.button("ارسال طلب دخول"):
        st.session_state.requests = st.session_state.requests + 1
        st.sidebar.markdown("[اضغط هنا وارسل طلب واتساب](https://wa.me/?text=السلام%20عليكم%20ابو%20صقر%20اريد%20اذن%20دخول)", unsafe_allow_html=True)
        st.sidebar.success("تم تسجيل طلبك")
st.header("البحث")
search = st.text_input("اكتب رمز العملة مثلا: BTC او STRK او ENA")
if st.button("بحث"):
    sym = "BTCUSDT"
    if search:
        sym = search.upper() + "USDT"
    try:
        d = requests.get(f"https://api.binance.com/api/v3/klines?symbol={sym}&interval=1h&limit=200", timeout=10).json()
        df = pd.DataFrame(d, columns=["t","o","h","l","c","v","a","b","cc","dd","e","f"])
        df = df[["o","h","l","c","v"]].astype(float)
        price = df["c"].iloc[-1]
        ema50 = df["c"].ewm(span=50).mean().iloc[-1]
        ema200 = df["c"].ewm(span=200).mean().iloc[-1]
        delta = df["c"].diff()
        gain = delta.where(delta > 0, 0).rolling(14).mean().iloc[-1]
        loss = -delta.where(delta < 0, 0).rolling(14).mean().iloc[-1]
        denom = loss
        if denom == 0:
            denom = 1
        rsi = 100 - (100 / (1 + gain / denom))
        support = df["l"].tail(50).min()
        resistance = df["h"].tail(50).max()
        score = 0
        if price > ema50:
            score = score + 1
        if price > ema200:
            score = score + 1
        if rsi > 50:
            score = score + 1
        if price > resistance * 0.99:
            score = score + 1
        if score >= 3:
            signal = "صاعدة مؤكدة"
            entry = price
            t1 = resistance
            t2 = resistance * 1.02
            stop = support
        elif score <= 1:
            signal = "هابطة - لا تدخل شراء"
            entry = price
            t1 = support
            t2 = support * 0.98
            stop = resistance
        else:
            signal = "انتظار - لا تدخل"
            entry = price
            t1 = resistance
            t2 = resistance * 1.02
            stop = support
        st.subheader(f"{search.upper()} | السعر: {round(price,6)} | {signal}")
        st.write(f"RSI: {round(rsi,1)} | الدعم: {round(support,6)} | المقاومة: {round(resistance,6)}")
        if is_admin:
            st.subheader("الرسم البياني والشموع")
            st.line_chart(df["c"])
            st.write(f"الدخول: {round(entry,6)}")
            st.write(f"الهدف 1: {round(t1,6)}")
            st.write(f"الهدف 2: {round(t2,6)}")
            st.write(f"وقف الخسارة: {round(stop,6)}")
            st.write("معلومات محدثة الآن")
        else:
            st.write("للزائر: صاعدة / هابطة + اخبار فقط")
    except Exception:
        st.error("ما لقيت العملة، جرب رمز ثاني")
if is_admin:
    st.header("الصاعد والهابط + الحيتان")
    try:
        data = requests.get("https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=50&page=1&price_change_percentage=24h", timeout=10).json()
        c1, c2, c3 = st.columns(3)
        with c1:
            st.subheader("صاعدة")
            for c in data:
                if c['price_change_percentage_24h'] and c['price_change_percentage_24h'] > 3:
                    st.write(f"{c['symbol'].upper()} +{round(c['price_change_percentage_24h'],2)}%")
        with c2:
            st.subheader("هابطة")
            for c in data:
                if c['price_change_percentage_24h'] and c['price_change_percentage_24h'] < -3:
                    st.write(f"{c['symbol'].upper()} {round(c['price_change_percentage_24h'],2)}%")
        with c3:
            st.subheader("حيتان - خاص فيك")
            for c in data:
                if c['price_change_percentage_24h'] and abs(c['price_change_percentage_24h']) > 5:
                    typ = "حوت شراء"
                    if c['price_change_percentage_24h'] < 0:
                        typ = "حوت بيع"
                    st.write(f"{typ} {c['symbol'].upper()} {round(c['price_change_percentage_24h'],2)}%")
    except Exception:
        st.write("تعذر التحميل")
    if st.button("تحديث الآن"):
        st.rerun()
else:
    st.header("اخبار السوق للزائر")
    st.write("تابع الشريط الملون فوق - اخضر صاعد - احمر هابط - اصفر متوسط")
