import streamlit as st

st.set_page_config(page_title="دردشة المراني", page_icon="💬")
st.title("💬 دردشة المراني")
st.write("أهلاً فيك، اسألني أي شي!")

if "messages" not in st.session_state:
    st.session_state.messages = []

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.write(m["content"])

q = st.chat_input("اكتب رسالتك هنا...")

if q:
    st.session_state.messages.append({"role": "user", "content": q})
    with st.chat_message("user"):
        st.write(q)
    reply = f"وصلتني رسالتك: {q} - هذا رد تجريبي من تطبيقك!"
    st.session_state.messages.append({"role": "assistant", "content": reply})
    with st.chat_message("assistant"):
        st.write(reply)
