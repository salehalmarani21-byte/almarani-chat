import streamlit as st
import requests, pandas as pd
from datetime import datetime
st.set_page_config(page_title="ابو صقر", layout="wide")
st.title("برنامج ابو صقر V2")
BASE="https://data-api.binance.vision"
FAPI="https://fapi.binance.com"
def get(url, p=None):
    try:
        r=requests.get(url, params=p, timeout=8)
        if r.status_code==200:
            return r.json()
    except:
        pass
    return None
try:
    dom=requests.get("https://api.coingecko.com/api/v3/global", timeout=8).json()['data']['market_cap_percentage']['btc']
except:
    dom=50
st.write(f"سيطرة البيتكوين: {round(dom,1)}% - الوقت {datetime.now().strftime('%H:%M:%S')}")
pw=st.sidebar.text_input("كلمة السر", type="password")
is_admin=(pw=="almrenis123")
def whale(sym):
    d=get(BASE+"/api/v3/aggTrades", {"symbol":sym+"USDT","limit":1000})
    if not d:
        return 0,0,0,0,False
    b=0
    s=0
    mi=0
    mo=0
    big=0
    for t in d:
        v=float(t["p"])*float(t["q"])
        if v>=50000:
            if t["m"]==False:
                b+=1
                mi+=v
            else:
                s+=1
                mo+=v
            if v>=200000:
                big+=1
    ok=False
    if big>=2:
        if mi+mo>=500000:
            if abs(b-s)>=2:
                ok=True
    return b,s,mi,mo,ok
def fut(sym):
    oi=None
    fund=None
    d1=get(FAPI+"/fapi/v1/openInterest", {"symbol":sym+"USDT"})
    if d1:
        oi=d1.get("openInterest")
    d2=get(FAPI+"/fapi/v1/fundingRate", {"symbol":sym+"USDT","limit":1})
    if d2:
        fund=float(d2[-1]["fundingRate"])*100
    return oi,fund
def show(sym):
    k=get(BASE+"/api/v3/klines", {"symbol":sym+"USDT","interval":"1h","limit":50})
    if not k:
        st.error("ما وصلت البيانات")
        return
    closes=[float(x[4]) for x in k]
    price=closes[-1]
    b,s,mi,mo,ok=whale(sym)
    oi,fund=fut(sym)
    score=0
    if ok:
        score+=40
    if oi:
        score+=20
    if fund is not None:
        if abs(fund)<0.05:
            score+=20
    if b>s:
        score+=10
    st.write(f"### {sym} | سعر {round(price,6)} | نقاط {score}/100")
    st.write(f"حوت شراء {b} | بيع {s} | دخلت {round(mi):,}$ | خرجت {round(mo):,}$")
    st.write(f"OI: {oi} | Funding: {round(fund,4) if fund is not None else 'غير متوفر'}%")
    if score>=70 and ok:
        if b>s:
            st.success("شراء قوي - حوت مؤكد")
        else:
            st.warning("بيع قوي - حوت مؤكد")
    elif score>=40:
        st.info("اشارة متوسطة - انتظر")
    else:
        st.info("انتظار - لا حوت مؤكد")
    st.line_chart(closes)
sym=st.text_input("اكتب العملة مثل STRK", "BTC")
if st.button("تحليل"):
    show(sym.strip().upper())
if st.button("تحديث"):
    st.rerun()
