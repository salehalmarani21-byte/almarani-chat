import streamlit as st
import requests
import time
st.set_page_config(layout="wide")
st.title("رادار الحيتان - Binance")
BASE = "https://data-api.binance.vision"
def get_coins():
    r = requests.get(BASE + "/api/v3/exchangeInfo")
    d = r.json()
    out = []
    for s in d["symbols"]:
        if s["status"] == "TRADING":
            if s["quoteAsset"] == "USDT":
                out.append(s["baseAsset"])
    return sorted(out)
def get_k(symbol):
    u = BASE + "/api/v3/klines"
    p = {"symbol": symbol + "USDT"}
    p["interval"] = "1h"
    p["limit"] = 100
    r = requests.get(u, params=p)
    return r.json()
def get_w(symbol):
    u = BASE + "/api/v3/aggTrades"
    p = {"symbol": symbol + "USDT"}
    p["limit"] = 100
    r = requests.get(u, params=p)
    tr = r.json()
    b = 0
    s = 0
    for t in tr:
        v = float(t["p"]) * float(t["q"])
        if v >= 50000:
            if t["m"] == False:
                b = b + 1
            else:
                s = s + 1
    return b, s
coins = get_coins()
sym = st.selectbox("اختر العملة", coins)
sym = coins[coins.index("BTC")] if sym == "" else sym
if st.button("تحليل"):
    k = get_k(sym)
    closes = []
    highs = []
    lows = []
    for row in k:
        closes.append(float(row[4]))
        highs.append(float(row[2]))
        lows.append(float(row[3]))
    price = closes[-1]
    sup = min(lows[-50:])
    res = max(highs[-50:])
    b, s = get_w(sym)
    st.write("السعر اللحظي:")
    st.metric(sym, price)
    st.write("المصدر: Binance")
    st.write("آخر تحديث: الآن")
    if b > s and b >= 2:
        st.success("الحيتان تشتري")
        entry = price
        stop = sup * 0.995
        risk = entry - stop
        t1 = entry + risk * 2
        t2 = entry + risk * 3
        st.write("الدخول:")
        st.write(entry)
        st.write("وقف الخسارة:")
        st.write(stop)
        st.write("هدف 1:")
        st.write(t1)
        st.write("هدف 2:")
        st.write(t2)
    elif s > b and s >= 2:
        st.warning("الحيتان تبيع - لا تدخل شراء")
        st.write("الدعم:")
        st.write(sup)
        st.write("المقاومة:")
        st.write(res)
    else:
        st.info("انتظار - لا حيتان الآن")
        st.write("الدعم:")
        st.write(sup)
        st.write("المقاومة:")
        st.write(res)
        st.write("منطقة الدخول عند الدعم:")
        st.write(sup)
