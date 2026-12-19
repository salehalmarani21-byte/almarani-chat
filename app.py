import streamlit as st
import requests, pandas as pd, urllib.parse
st.set_page_config(page_title="برنامج ابو صقر", layout="wide")
BASE="https://data-api.binance.vision"

# --- عداد الزوار ---
if "visitors" not in st.session_state:
    st.session_state.visitors=1
    st.session_state.requests=0
else:
    st.session_state.visitors+=1

# --- حالة السوق ---
try:
    g=requests.get("https://api.coingecko.com/api/v3/global",timeout=10).json()['data']
    dom=g['market_cap_percentage']['btc']
except: dom=50
if dom>52: col="green"; txt="السوق صاعد - السوق قوي"
elif dom<48: col="red"; txt="السوق هابط - انتظر"
else: col="#FFC107"; txt="السوق متوسط / ضعيف"
st.markdown(f"<div style='background:{col};padding:12px;text-align:center;color:white;font-size:20px;border-radius:10px'>{txt} | سيطرة البيتكوين: {round(dom,1)}%</div>",unsafe_allow_html=True)
st.title("برنامج ابو صقر - رادار الحيتان")

# --- دخول مدير / زائر ---
st.sidebar.header("الدخول")
pw=st.sidebar.text_input("كلمة السر للمدير",type="password")
is_admin=(pw=="almrenis123")
if is_admin:
    st.sidebar.success("اهلا ابو صقر - صفحة المدير")
    st.sidebar.metric("عدد الزوار",st.session_state.visitors)
    st.sidebar.metric("عدد الطلبات",st.session_state.requests)
else:
    st.sidebar.write("انت زائر")
    if st.sidebar.button("ارسال طلب دخول"):
        st.session_state.requests+=1
        st.sidebar.markdown("[اضغط هنا وارسل طلب واتساب](https://wa.me/?text=السلام%20عليكم%20ابو%20صقر%20اريد%20اذن%20دخول)",unsafe_allow_html=True)

# --- دوال ---
def get_top(n=100):
    try:
        r=requests.get(BASE+"/api/v3/ticker/24hr",timeout=15).json()
        out=[]
        for x in r:
            if x["symbol"].endswith("USDT"): out.append((x["symbol"][:-4],float(x["quoteVolume"])))
        out.sort(key=lambda y:y[1],reverse=True)
        return [x[0] for x in out[:n]]
    except: return ["BTC","ETH","SOL","BNB","XRP","DOGE"]

def get_k(sym):
    p={"symbol":sym+"USDT","interval":"1h","limit":100}
    return requests.get(BASE+"/api/v3/klines",params=p,timeout=15).json()

def get_w(sym):
    p={"symbol":sym+"USDT","limit":500}
    tr=requests.get(BASE+"/api/v3/aggTrades",params=p,timeout=15).json()
    b=s=0; money_in=money_out=0
    for t in tr:
        v=float(t["p"])*float(t["q"])
        if v>=10000:
            if t["m"]==False: b+=1; money_in+=v
            else: s+=1; money_out+=v
    return b,s,money_in,money_out

def levels(closes,highs,lows,price):
    # مقاومات = قمم سابقة فوق السعر، دعوم = قيعان سابقة تحت السعر
    res=sorted(set([h for h in highs if h>price*1.001]))
    sup=sorted(set([l for l in lows if l<price*0.999]),reverse=True)
    return sup,res

def show(sym,price,sup_all,res_all,b,s,mi,mo,source="عملة"):
    st.write(f"### {sym} | السعر: {round(price,6)} | {source}")
    st.write(f"حيتان شراء: {b} | حيتان بيع: {s} | دخلت سيولة: {round(mi):,} $ | خرجت سيولة: {round(mo):,} $")
    if is_admin:
        if b>s and b>=2:
            sup=res_all[0] if res_all else price*0.98
            # منطقة دخول = بين السعر والدعم القريب
            entry_low=min(price,sup_all[0] if sup_all else price*0.995)
            stop=sup_all[0]*0.995 if sup_all else price*0.98
            targets=res_all[:4]  # ديناميكي 1-4 حسب الشموع
            st.success(f"🟢 شراء - {sym} - دخلت الحيتان شراء")
            st.write(f"منطقة الدخول: {round(entry_low,6)} - {round(price,6)} | وقف الخسارة: {round(stop,6)}")
            for i,t in enumerate(targets,1): st.write(f"هدف {i}: {round(t,6)}")
            if not targets: st.write("هدف 1: لا مقاومة قريبة")
            msg=f"🐋 حوت شراء {sym} | دخول {round(entry_low,6)}-{round(price,6)} | اهداف {', '.join([str(round(x,6)) for x in targets])} | وقف {round(stop,6)} | سيولة دخلت {round(mi):,}$"
            st.markdown(f"[📲 ارسل التنبيه لواتسابي](https://wa.me/?text={urllib.parse.quote(msg)})")
        elif s>b and s>=2:
            res=res_all[0] if res_all else price*1.02
            entry_high=max(price,res_all[0] if res_all else price*1.005)
            stop=res_all[0]*1.005 if res_all else price*1.02
            targets=sup_all[:4]
            st.warning(f"🔴 بيع - {sym} - دخلت الحيتان بيع")
            st.write(f"منطقة دخول البيع: {round(price,6)} - {round(entry_high,6)} | وقف الخسارة: {round(stop,6)}")
            for i,t in enumerate(targets,1): st.write(f"هدف {i}: {round(t,6)}")
            msg=f"🔴 حوت بيع {sym} | دخول بيع {round(price,6)}-{round(entry_high,6)} | اهداف {', '.join([str(round(x,6)) for x in targets])} | وقف {round(stop,6)} | سيولة خرجت {round(mo):,}$"
            st.markdown(f"[📲 ارسل التنبيه لواتسابي](https://wa.me/?text={urllib.parse.quote(msg)})")
        else:
            st.info(f"⚪ انتظار - {sym} - لا حيتان الآن")
    else:
        st.write("للزائر: صاعدة / هابطة + اخبار فقط")

def analyze_crypto(sym):
    k=get_k(sym)
    closes=[float(r[4]) for r in k]; highs=[float(r[2]) for r in k]; lows=[float(r[3]) for r in k]
    price=closes[-1]
    sup,res=levels(closes,highs,lows,price)
    b,s,mi,mo=get_w(sym)
    # RSI + EMA للعرض
    df=pd.DataFrame(closes,columns=["c"])
    ema50=df["c"].ewm(span=50).mean().iloc[-1]
    delta=df["c"].diff(); gain=delta.where(delta>0,0).rolling(14).mean().iloc[-1]; loss=-delta.where(delta<0,0).rolling(14).mean().iloc[-1] or 1
    rsi=100-(100/(1+gain/loss))
    st.write(f"RSI: {round(rsi,1)} | EMA50: {round(ema50,6)} | الدعم: {round(sup[0],6) if sup else 0} | المقاومة: {round(res[0],6) if res else 0}")
    st.line_chart(df["c"])
    show2(sym,price,sup,res,b,s,mi,mo,"عملة رقمية")

# --- 1. بحث عملة ---
st.header("🔍 بحث عن عملة معينة")
coins=get_top(100)
c1,c2=st.columns([3,1])
with c1: sym2=st.selectbox("اختر العملة",coins)
with c2: txt_search=st.text_input("أو اكتب رمز جديد مثل STRK")
if st.button("تحليل العملة"):
    try:
        s=(txt_search.strip().upper() or sym2)
        analyze_crypto(s)
    except: st.error("ما لقيت العملة، جرب رمز ثاني")

# --- 2. فحص كل العملات ---
st.header("🐋 فحص كل العملات - وين دخلت الحيتان؟")
if st.button("افحص كل العملات"):
    found=0
    for sym in get_top(30):
        try:
            k=get_k(sym); closes=[float(r[4]) for r in k]; highs=[float(r[2]) for r in k]; lows=[float(r[3]) for r in k]
            price=closes[-1]; sup,res=levels(closes,highs,lows,price); b,s,mi,mo=get_w(sym)
            if (b>s and b>=2) or (s>b and s>=2):
                found+=1; show(sym,price,sup,res,b,s,mi,mo)
                st.write("---")
        except: continue
    if found==0: st.info("لا حيتان الآن في أقوى 30 عملة - جرب بعد شوي")

# --- 3. أسهم ---
st.header("📈 الأسهم - أمريكية وسعودية")
stocks={"AAPL - أبل":"aapl.us","TSLA - تسلا":"tsla.us","NVDA - انفيديا":"nvda.us","MSFT - مايكروسوفت":"msft.us","GOOGL - قوقل":"googl.us","AMZN - أمازون":"amzn.us","META - ميتا":"meta.us","2222 - أرامكو":"2222.sa","1120 - الراجحي":"1120.sa","7010 - STC":"7010.sa"}
sel=st.selectbox("اختر السهم",list(stocks.keys()))
if st.button("تحليل السهم"):
    try:
        code=stocks[sel]
        df=pd.read_csv(f"https://stooq.com/q/d/l/?s={code}&i=d")
        closes=df["Close"].tolist(); highs=df["High"].tolist(); lows=df["Low"].tolist(); price=closes[-1]
        sup,res=levels(closes,highs,lows,price)
        # للأسهم ما فيه حيتان Binance، نعتمد على الشموع والسيولة من الحجم
        st.write(f"السهم: {sel} | السعر: {price}")
        if price>sup[0] if sup else False: pass
        # إشارة بسيطة: فوق آخر قاع = شراء، تحت آخر قمة = بيع
        if len(res)>0 and len(sup)>0:
            if price> (sup[0]+res[0])/2:
                st.success(f"🟢 شراء - {sel}")
                st.write(f"منطقة الدخول: {round(sup[0],2)} - {round(price,2)} | وقف: {round(sup[0]*0.995,2)}")
                for i,t in enumerate(res[:4],1): st.write(f"هدف {i}: {round(t,2)}")
            else:
                st.warning(f"🔴 بيع - {sel}")
                st.write(f"منطقة دخول البيع: {round(price,2)} - {round(res[0],2)} | وقف: {round(res[0]*1.005,2)}")
                for i,t in enumerate(sup[:4],1): st.write(f"هدف {i}: {round(t,2)}")
        st.line_chart(df["Close"].tail(100))
    except: st.error("تعذر جلب السهم الآن")

# --- 4. صاعدة / هابطة / حيتان من CoinGecko ---
if is_admin:
    st.header("الصاعد والهابط + الحيتان")
    try:
        data=requests.get("https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=50&page=1&price_change_percentage=24h",timeout=10).json()
        cc1,cc2,cc3=st.columns(3)
        with cc1:
            st.subheader("صاعدة")
            for c in data:
                if c['price_change_percentage_24h'] and c['price_change_percentage_24h']>3:
                    p=c['current_price']; st.write(f"{c['symbol'].upper()} +{round(c['price_change_percentage_24h'],2)}% | {round(p,6)} | دخول {round(p,6)} | هدف1 {round(c['high_24h'],6)} | وقف {round(c['low_24h'],6)}")
        with cc2:
            st.subheader("هابطة")
            for c in data:
                if c['price_change_percentage_24h'] and c['price_change_percentage_24h']<-3:
                    p=c['current_price']; st.write(f"{c['symbol'].upper()} {round(c['price_change_percentage_24h'],2)}% | {round(p,6)} | دخول بيع {round(p,6)} | هدف1 {round(c['low_24h'],6)} | وقف {round(c['high_24h'],6)}")
        with cc3:
            st.subheader("حيتان")
            for c in data:
                if c['price_change_percentage_24h'] and abs(c['price_change_percentage_24h'])>5:
                    p=c['current_price']
                    if c['price_change_percentage_24h']>0: st.write(f"حوت شراء {c['symbol'].upper()} | دخول {round(p,6)} | هدف1 {round(c['high_24h'],6)} | هدف2 {round(p*1.05,6)} | وقف {round(c['low_24h'],6)}")
                    else: st.write(f"حوت بيع {c['symbol'].upper()} | دخول بيع {round(p,6)} | هدف1 {round(c['low_24h'],6)} | هدف2 {round(p*0.95,6)} | وقف {round(c['high_24h'],6)}")
    except: st.write("تعذر التحميل")
else:
    st.header("اخبار السوق للزائر")
    st.write("تابع الشريط الملون فوق - اخضر صاعد - احمر هابط - اصفر متوسط")

if st.button("تحديث الآن"): st.rerun()
    def show2(sym,price,sup_all,res_all,b,s,mi,mo):
    st.write(f"### {sym}")
    st.write(f"Price: {round(price,4)}")
    if b>s and b>=2:
        entry = price
        stop = round(price*0.98,4)
        t1 = round(price*1.02,4)
        t2 = round(price*1.04,4)
        t3 = round(price*1.06,4)
        st.success("LONG - شراء")
        st.table({"Level": ["Entry","TP1","TP2","TP3","SL"],"Price": [entry,t1,t2,t3,stop]})
    elif s>b and s>=2:
        entry = price
        stop = round(price*1.02,4)
        t1 = round(price*0.98,4)
        t2 = round(price*0.96,4)
        t3 = round(price*0.94,4)
        st.warning("SHORT - بيع")
        st.table({"Level": ["Entry","TP1","TP2","TP3","SL"],"Price": [entry,t1,t2,t3,stop]})
    else:
        st.info("لا توجد حيتان الان")
