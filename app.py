# -*-# -*- coding: utf-8 -*-
import streamlit as st
import requests, pandas as pd, urllib.parse, time
from datetime import datetime
st.set_page_config(page_title="برنامج ابو صقر الاحترافي", layout="wide")
st.markdown("**⚠️ بيانات فقط - ليست نصيحة مالية.**")
SPOT_BASES = ["https://data-api.binance.vision", "https://api.binance.com", "https://api1.binance.com"]
FUT_BASES = ["https://fapi.binance.com", "https://fapi.binance.us", "https://data-api.binance.vision"]
def get_json_spot(path, params=None):
    for base in SPOT_BASES:
        try:
            r = requests.get(base + path, params=params, timeout=8)
            if r.status_code == 200: return r.json(), base
        except: continue
    return None, None
def get_json_fut(path, params=None):
    for base in FUT_BASES:
        try:
            r = requests.get(base + path, params=params, timeout=8)
            if r.status_code == 200: return r.json(), base
        except: continue
    return None, None
try:
    g = requests.get("https://api.coingecko.com/api/v3/global", timeout=10).json()['data']
    dom = g['market_cap_percentage']['btc']
except: dom = 50
if dom > 52: col, txt = "green", "السوق صاعد - قوي"
elif dom < 48: col, txt = "red", "السوق هابط - انتظر"
else: col, txt = "#FFC107", "السوق متوسط / ضعيف"
st.markdown(f"<div style='background:{col};padding:12px;text-align:center;color:white;font-size:20px;border-radius:10px'>{txt} | سيطرة البيتكوين: {round(dom,1)}% | {datetime.now().strftime('%H:%M:%S')}</div>", unsafe_allow_html=True)
st.title("🦅 برنامج ابو صقر - رادار الحيتان الاحترافي V2")
st.sidebar.header("الدخول")
pw = st.sidebar.text_input("كلمة السر للمدير", type="password")
is_admin = (pw == "almrenis123")
if is_admin: st.sidebar.success("اهلا ابو صقر - مدير")
else: st.sidebar.write("انت زائر")
@st.cache_data(ttl=60)
def get_all_symbols():
    data, _ = get_json_spot("/api/v3/exchangeInfo")
    if data: return sorted(set([s["baseAsset"] for s in data["symbols"] if s["status"]=="TRADING" and s["quoteAsset"]=="USDT"]))
    return ["BTC","ETH","SOL","BNB","XRP","DOGE","STRK","PEPE","SUI"]
@st.cache_data(ttl=60)
def get_top(n=100):
    data, _ = get_json_spot("/api/v3/ticker/24hr")
    if data:
        out=[]
        for x in data:
            if x["symbol"].endswith("USDT"): out.append((x["symbol"][:-4], float(x["quoteVolume"])))
        out.sort(key=lambda y: y[1], reverse=True)
        return [x[0] for x in out[:n]]
    return ["BTC","ETH","SOL","BNB"]
def get_k(sym):
    data, _ = get_json_spot("/api/v3/klines", {"symbol": sym+"USDT", "interval":"1h", "limit":100})
    if not data: raise Exception("ما وصلت الشموع")
    return data
def get_whale(sym):
    data, _ = get_json_spot("/api/v3/aggTrades", {"symbol": sym+"USDT", "limit":1000})
    if not data: return 0,0,0,0,False,0
    b=s=0; mi=mo=0; big_buy=big_sell=0
    for t in data:
        v=float(t["p"])*float(t["q"])
        if v>=50000:
            if t["m"]==False: b+=1; mi+=v
            else: s+=1; mo+=v
            if v>=200000:
                if t["m"]==False: big_buy+=1
                else: big_sell+=1
    total=mi+mo
    confirmed=(big_buy+big_sell>=2) and (total>=500000) and (abs(b-s)>=2)
    return b,s,mi,mo,confirmed,total coding: utf-8 -*-
import streamlit as st
import requests, pandas as pd, urllib.parse, time
from datetime import datetime
st.set_page_config(page_title="برنامج ابو صقر الاحترافي", layout="wide")
st.markdown("**⚠️ بيانات فقط - ليست نصيحة مالية.**")
SPOT_BASES = ["https://data-api.binance.vision", "https://api.binance.com", "https://api1.binance.com"]
FUT_BASES = ["https://fapi.binance.com", "https://fapi.binance.us", "https://data-api.binance.vision"]
def get_json_spot(path, params=None):
    for base in SPOT_BASES:
        try:
            r = requests.get(base + path, params=params, timeout=8)
            if r.status_code == 200: return r.json(), base
        except: continue
    return None, None
def get_json_fut(path, params=None):
    for base in FUT_BASES:
        try:
            r = requests.get(base + path, params=params, timeout=8)
            if r.status_code == 200: return r.json(), base
        except: continue
    return None, None
try:
    g = requests.get("https://api.coingecko.com/api/v3/global", timeout=10).json()['data']
    dom = g['market_cap_percentage']['btc']
except: dom = 50
if dom > 52: col, txt = "green", "السوق صاعد - قوي"
elif dom < 48: col, txt = "red", "السوق هابط - انتظر"
else: col, txt = "#FFC107", "السوق متوسط / ضعيف"
st.markdown(f"<div style='background:{col};padding:12px;text-align:center;color:white;font-size:20px;border-radius:10px'>{txt} | سيطرة البيتكوين: {round(dom,1)}% | {datetime.now().strftime('%H:%M:%S')}</div>", unsafe_allow_html=True)
st.title("🦅 برنامج ابو صقر - رادار الحيتان الاحترافي V2")
st.sidebar.header("الدخول")
pw = st.sidebar.text_input("كلمة السر للمدير", type="password")
is_admin = (pw == "almrenis123")
if is_admin: st.sidebar.success("اهلا ابو صقر - مدير")
else: st.sidebar.write("انت زائر")
@st.cache_data(ttl=60)
def get_all_symbols():
    data, _ = get_json_spot("/api/v3/exchangeInfo")
    if data: return sorted(set([s["baseAsset"] for s in data["symbols"] if s["status"]=="TRADING" and s["quoteAsset"]=="USDT"]))
    return ["BTC","ETH","SOL","BNB","XRP","DOGE","STRK","PEPE","SUI"]
@st.cache_data(ttl=60)
def get_top(n=100):
    data, _ = get_json_spot("/api/v3/ticker/24hr")
    if data:
        out=[]
        for x in data:
            if x["symbol"].endswith("USDT"): out.append((x["symbol"][:-4], float(x["quoteVolume"])))
        out.sort(key=lambda y: y[1], reverse=True)
        return [x[0] for x in out[:n]]
    return ["BTC","ETH","SOL","BNB"]
def get_k(sym):
    data, _ = get_json_spot("/api/v3/klines", {"symbol": sym+"USDT", "interval":"1h", "limit":100})
    if not data: raise Exception("ما وصلت الشموع")
    return data
def get_whale(sym):
    data, _ = get_json_spot("/api/v3/aggTrades", {"symbol": sym+"USDT", "limit":1000})
    if not data: return 0,0,0,0,False,0
    b=s=0; mi=mo=0; big_buy=big_sell=0
    for t in data:
        v=float(t["p"])*float(t["q"])
        if v>=50000:
            if t["m"]==False: b+=1; mi+=v
            else: s+=1; mo+=v
            if v>=200000:
                if t["m"]==def get_depth(sym, price):
    data, _ = get_json_spot("/api/v3/depth", {"symbol": sym+"USDT", "limit":100})
    if not data: return None,None,0,0
    bids=[(float(p),float(q)) for p,q in data.get("bids",[]) if float(p)<price]
    asks=[(float(p),float(q)) for p,q in data.get("asks",[]) if float(p)>price]
    sup=max(bids, key=lambda x: x[0]*x[1])[0] if bids else None
    res=min(asks, key=lambda x: x[0]*x[1])[0] if asks else None
    bid_vol=sum([x[0]*x[1] for x in bids[:20]]); ask_vol=sum([x[0]*x[1] for x in asks[:20]])
    return sup,res,bid_vol,ask_vol
def get_futures(sym):
    oi=None; funding=None; ls=None
    d1,_=get_json_fut("/fapi/v1/openInterest", {"symbol": sym+"USDT"})
    if d1:
        try: oi=float(d1.get("openInterest",0))
        except: pass
    d2,_=get_json_fut("/fapi/v1/fundingRate", {"symbol": sym+"USDT", "limit":1})
    if d2 and len(d2)>0:
        try: funding=float(d2[-1].get("fundingRate",0))*100
        except: pass
    d3,_=get_json_fut("/futures/data/globalLongShortAccountRatio", {"symbol": sym+"USDT", "period":"1h", "limit":2})
    if d3 and len(d3)>=1:
        try: ls=float(d3[-1].get("longShortRatio",0))
        except: pass
    return oi, funding, ls
def calc_score(b,s,confirmed,oi,funding,ls,bid_vol,ask_vol,rsi,vol_spike):
    score=0; reasons=[]
    if confirmed: score+=25; reasons.append("حوت مؤكد +25")
    elif b+s>=2: score+=10; reasons.append("نشاط كبير +10")
    if oi and oi>0: score+=15; reasons.append(f"OI مفتوح {round(oi):,} +15")
    if funding is not None:
        if abs(funding)<0.05: score+=15; reasons.append(f"تمويل متوازن {round(funding,4)}% +15")
        elif abs(funding)>0.2: score-=10; reasons.append(f"تمويل خطير {round(funding,4)}% -10")
    if ls:
        if ls>1.2: score+=10; reasons.append(f"الاغلبية شراء {round(ls,2)} +10")
        elif ls<0.8: score+=10; reasons.append(f"الاغلبية بيع {round(ls,2)} +10")
    if bid_vol>ask_vol*1.3: score+=10; reasons.append("جدار شراء اقوى +10")
    elif ask_vol>bid_vol*1.3: score+=10; reasons.append("جدار بيع اقوى +10")
    if 30<rsi<70: score+=10; reasons.append(f"RSI متوازن {round(rsi,1)} +10")
    if vol_spike: score+=15; reasons.append("حجم مفاجئ +15")
    return max(0,min(100,score)), reasons
def show_pro(sym, price, sup_c, res_c, b,s,mi,mo,confirmed):
    now=datetime.now().strftime("%H:%M:%S")
    sup_d,res_d,bid_vol,ask_vol=get_depth(sym,price)
    oi,funding,ls=get_futures(sym)
    k=get_k(sym); closes=[float(r[4]) for r in k]; vols=[float(r[5]) for r in k]
    df=pd.DataFrame(closes,columns=["c"]); ema50=df["c"].ewm(span=50).mean().iloc[-1]
    delta=df["c"].diff(); gain=delta.where(delta>0,0).rolling(14).mean().iloc[-1]; loss=-delta.where(delta<0,0).rolling(14).mean().iloc[-1] or 1
    rsi=100-(100/(1+gain/loss))
    vol_spike=vols[-1] > (sum(vols[-11:-1])/10*1.5) if len(vols)>11 else False
    score,reasons=calc_score(b,s,confirmed,oi,funding,ls,bid_vol,ask_vol,rsi,vol_spike)
    sup=sup_d if sup_d else (sup_c[0] if sup_c else price*0.98)
    res=res_d if res_d else (res_c[0] if res_c else price*1.02)
    st.markdown(f"### {sym} | السعر {round(price,6)} | النقاط: **{score}/100** | الوقت {now}")
    st.write(f"RSI: {round(rsi,1)} | EMA50: {round(ema50,6)} | الدعم من الدفتر: {round(sup,6)} | المقاومة: {round(res,6)}")
    st.write(f"حوت شراء: {b} | حوت بيع: {s} | سيولة دخلت: {round(mi):,}$ | خرجت: {round(mo):,}$")
    st.write(f"Open Interest: {round(oi):,}$" if oi else "Open Interest: غير متوفر - جرب تحديث")
    st.write(f"Funding Rate: {round(funding,4)}%" if funding is not None else "Funding: غير متوفر")
    st.write(f"Long/Short: {round(ls,2)}" if ls else "Long/Short: غير متوفر")
    st.write(" | ".join(reasons)); st.progress(score/100)
    if score>=70 and confirmed:
        if b>s:
            stop=sup*0.995; st.success(f"🟢 شراء قوي - {sym} - نقاط {score}")
            st.write(f"دخول: {round(min(price,sup),6)} - {round(price,6)} | وقف: {round(stop,6)} | هدف: {round(res,6)}")
            msg=f"اشارة قوية شراء {sym} نقاط {score} دخول {round(min(price,sup),6)} هدف {round(res,6)} وقف {round(stop,6)}"
            st.markdown(f"[📲 ارسال واتساب](https://wa.me/?text={urllib.parse.quote(msg)})")
        else:
            stop=res*1.005; st.warning(f"🔴 بيع قوي - {sym} - نقاط {score}")
            st.write(f"دخول بيع: {round(price,6)} - {round(max(price,res),6)} | وقف: {round(stop,6)} | هدف: {round(sup,6)}")
            msg=f"اشارة قوية بيع {sym} نقاط {score} دخول {round(price,6)} هدف {round(sup,6)} وقف {round(stop,6)}"
            st.markdown(f"[📲 ارسال واتساب](https://wa.me/?text={urllib.parse.quote(msg)})")
    elif score>=50: st.info(f"🟡 اشارة متوسطة {sym} - نقاط {score} - انتظر تأكيد")
    else: st.info(f"⚪ انتظار {sym} - نقاط {score} - لا يوجد حوت مؤكد")
    st.line_chart(df["c"])def analyze(sym):
    k=get_k(sym); closes=[float(r[4]) for r in k]; highs=[float(r[2]) for r in k]; lows=[float(r[3]) for r in k]; price=closes[-1]
    sup=sorted(set([l for l in lows if l<price*0.999]),reverse=True); res=sorted(set([h for h in highs if h>price*1.001]))
    b,s,mi,mo,confirmed,total=get_whale(sym)
    show_pro(sym,price,sup,res,b,s,mi,mo,confirmed)
st.header("🔍 بحث عن عملة")
all_syms=get_all_symbols(); coins=get_top(100)
c1,c2=st.columns([3,1])
with c1: sym2=st.selectbox("اختر العملة",coins)
with c2: txt=st.text_input("او اكتب رمز جديد مثل STRK")
if st.button("تحليل العملة"):
    s=(txt.strip().upper() or sym2)
    if s not in all_syms: st.error(f"العملة {s} غير موجودة في Binance USDT")
    else:
        try: analyze(s)
        except Exception as e: st.error(f"خطأ مؤقت: {e} - اضغط تحديث")
st.header("🐋 فحص كل العملات - الاحترافي")
if st.button("افحص كل العملات"):
    found=0
    for sym in get_top(30):
        try:
            k=get_k(sym); closes=[float(r[4]) for r in k]; highs=[float(r[2]) for r in k]; lows=[float(r[3]) for r in k]; price=closes[-1]
            sup=sorted(set([l for l in lows if l<price*0.999]),reverse=True); res=sorted(set([h for h in highs if h>price*1.001]))
            b,s,mi,mo,confirmed,total=get_whale(sym)
            if confirmed: found+=1; show_pro(sym,price,sup,res,b,s,mi,mo,confirmed); st.write("---")
        except: continue
    if found==0: st.info("لا حيتان مؤكدة الان - لا تدخل")
st.header("📈 الاسهم")
stocks={"AAPL - أبل":"aapl.us","TSLA - تسلا":"tsla.us","NVDA - انفيديا":"nvda.us","MSFT - مايكروسوفت":"msft.us","GOOGL - قوقل":"googl.us","AMZN - أمازون":"amzn.us","META - ميتا":"meta.us","2222 - أرامكو":"2222.sa","1120 - الراجحي":"1120.sa","7010 - STC":"7010.sa"}
sel=st.selectbox("اختر السهم",list(stocks.keys()))
if st.button("تحليل السهم"):
    try:
        df=pd.read_csv(f"https://stooq.com/q/d/l/?s={stocks[sel]}&i=d")
        closes=df["Close"].tolist(); highs=df["High"].tolist(); lows=df["Low"].tolist(); price=closes[-1]
        sup=sorted(set([l for l in lows if l<price*0.999]),reverse=True); res=sorted(set([h for h in highs if h>price*1.001]))
        st.write(f"السهم {sel} | السعر {price} | المصدر Stooq | {datetime.now().strftime('%H:%M:%S')}")
        if len(sup)>0 and len(res)>0:
            if price>(sup[0]+res[0])/2:
                st.success(f"🟢 شراء {sel}"); st.write(f"دخول {round(sup[0],2)}-{round(price,2)} | وقف {round(sup[0]*0.995,2)}")
                for i,t in enumerate(res[:4],1): st.write(f"هدف {i}: {round(t,2)}")
            else:
                st.warning(f"🔴 بيع {sel}"); st.write(f"دخول بيع {round(price,2)}-{round(res[0],2)} | وقف {round(res[0]*1.005,2)}")
                for i,t in enumerate(sup[:4],1): st.write(f"هدف {i}: {round(t,2)}")
        st.line_chart(df["Close"].tail(100))
    except Exception as e: st.error(f"تعذر جلب السهم: {e}")
if st.button("تحديث الان"):
    st.cache_data.clear(); st.rerun()
