import streamlit as st
import requests
import time

st.set_page_config(page_title="رادار الحيتان - Binance", layout="wide")
st.title("🐋 رادار الحيتان - Binance مباشرة")

BASE = "https://api.binance.com"

def get_all_coins():
    r = requests.get(f"{BASE}/api/v3/exchangeInfo", timeout=10)
    data = r.json()
    coins = []
    for s in data['symbols']:
        if s['status'] == 'TRADING' and s['quoteAsset'] == 'USDT':
            coins.append(s['baseAsset'])
    return sorted(coins)

def get_klines(symbol, interval="1h", limit=100):
    r = requests.get(f"{BASE}/api/v3/klines", params={"symbol": f"{symbol}USDT", "interval": interval, "limit": limit}, timeout=10)
    return r.json()

def get_depth(symbol):
    r = requests.get(f"{BASE}/api/v3/depth", params={"symbol": f"{symbol}USDT", "limit": 50}, timeout=10)
    return r.json()

def get_whales(symbol):
    r = requests.get(f"{BASE}/api/v3/aggTrades", params={"symbol": f"{symbol}USDT", "limit": 100}, timeout=10)
    trades = r.json()
    big_buys = 0
    big_sells = 0
    for t in trades:
        value = float(t['p']) * float(t['q'])
        if value >= 50000:
            if t['m'] == False:
                big_buys += 1
            else:
                big_sells += 1
    return big_buys, big_sellsdef analyze(symbol):
    klines = get_klines(symbol)
    if not klines:
        return None
    closes = [float(k[4]) for k in klines]
    highs = [float(k[2]) for k in klines]
    lows = [float(k[3]) for k in klines]
    price = closes[-1]
    support = min(lows[-50:])
    resistance = max(highs[-50:])
    avg = requests.get(f"{BASE}/api/v3/avgPrice", params={"symbol": f"{symbol}USDT"}, timeout=10).json()
    avg_price = float(avg['price'])
    if abs(price - avg_price) / avg_price > 0.002:
        return {"error": "بيانات قديمة - لا تدخل"}
    buys, sells = get_whales(symbol)
    depth = get_depth(symbol)
    buy_wall = sum(float(b[1]) for b in depth['bids'][:20])
    sell_wall = sum(float(a[1]) for a in depth['asks'][:20])
    if buys > sells and buys >= 2 and price > support:
        entry = price
        stop = support * 0.995
        risk = entry - stop
        target1 = entry + risk * 2
        target2 = entry + risk * 3
        signal = f"🐋 الحيتان داخلة شراء - ادخل {symbol}"
        side = "شراء"
    elif sells > buys and sells >= 2 and price < resistance:
        entry = price
        stop = resistance * 1.005
        risk = stop - entry
        target1 = entry - risk * 2
        target2 = entry - risk * 3
        signal = f"🐋 الحيتان تبيع - لا تدخل شراء {symbol}"
        side = "بيع / انتظار"
    else:
        entry = support
        stop = support * 0.995
        risk = abs(entry - stop) if entry != stop else price*0.01
        target1 = entry + risk * 2
        target2 = entry + risk * 3
        signal = f"انتظار - لا حيتان الآن في {symbol}"
        side = "انتظار"
    return {"price": price, "coins = get_all_coins()
symbol = st.selectbox("اختر العملة - كل عملات Binance موجودة", coins, index=coins.index("BTC") if "BTC" in coins else 0)
refresh = st.checkbox("🔄 تحديث تلقائي كل 10 ثواني", value=True)
if st.button("تحليل الآن") or refresh:
    res = analyze(symbol)
    if res and "error" in res:
        st.error(res["error"])
    elif res:
        st.success(f"آخر تحديث: قبل {int(time.time()-res['time'])} ثانية | المصدر: Binance API")
        st.metric(f"{symbol}/USDT السعر اللحظي", f"{res['price']:.6f}")
        st.write(f"**{res['signal']}**")
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("منطقة الدخول", f"{res['entry']:.6f}")
        col2.metric("وقف الخسارة", f"{res['stop']:.6f}")
        col3.metric("هدف 1", f"{res['t1']:.6f}")
        col4.metric("هدف 2", f"{res['t2']:.6f}")
        st.write(f"الدعم: {res['support']:.6f} | المقاومة: {res['resistance']:.6f}")
        st.write(f"🐋 صفقات حيتان شراء: {res['buys']} | صفقات حيتان بيع: {res['sells']}")
        if refresh:
            time.sleep(10)
            st.rerun()
st.divider()
st.subheader("📡 رادار الحيتان - وين الحيتان داخلة الآن؟")
if st.button("افحص الحيتان الآن"):
    top = ["BTC","ETH","SOL","STRK","XRP","DOGE","PEPE","ADA","AVAX","LINK"]
    for c in top:
        try:
            b, s = get_whales(c)
            if b >= 2:
                st.success(f"🐋 {c} - الحيتان تشتري - {b} صفقات كبيرة - راجع التحليل فوق")
            elif s >= 2:
                st.warning(f"🐋 {c} - الحيتان تبيع - {s} صفقات كبيرة - لا تدخل شراء")
        except:
            pass": support, "resistance": resistance, "entry": entry, "stop": stop, "t1": target1, "t2": target2, "signal": signal, "side": side, "buys": buys, "sells": sells, "buy_wall": buy_wall, "sell_wall": sell_wall, "time": time.time()}
