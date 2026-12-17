import streamlit as st

st.set_page_config(page_title="الدردشة المراني", page_icon="💬")
st.title("💬 الدردشة المراني")
st.write("أهلاً بك في دردشة المراني!")

if "messages" not in st.session_state:
    st.session_state.messages = []

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.write(m["content"])

prompt = st.chat_input("اكتب رسالتك هنا...")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)
    reply = "وصلتني رسالتك: " + prompt
    st.session_state.messages.append({"role": "assistant", "content": reply})
    with st.chat_message("assistant"):
        st.write(reply)
