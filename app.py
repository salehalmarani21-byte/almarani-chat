import streamlit as st
from datetime import datetime

try:
    from google import genai
except Exception:
    genai = None

st.set_page_config(page_title="Almarani Chat", page_icon="💬", layout="centered")

st.title("💬 Almarani Chat")
st.caption("مرحباً بك في تطبيق الشات")

api_key = st.secrets.get("GEMINI_API_KEY", "") if hasattr(st, "secrets") else ""

if not api_key:
    st.warning("حط مفتاح GEMINI_API_KEY في Secrets في Streamlit")
    st.stop()

if genai is None:
    st.error("مكتبة google-genai غير موجودة في requirements.txt")
    st.stop()

client = genai.Client(api_key=api_key)

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

prompt = st.chat_input("اكتب رسالتك هنا...")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("يفكر..."):
            try:
                response = client.models.generate_content(
                    model="gemini-2.0-flash",
                    contents=prompt,
                )
                answer = response.text or "ما وصل رد"
            except Exception as e:
                answer = f"صار خطأ: {e}"
        st.markdown(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})

st.caption(f"آخر تحديث: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
