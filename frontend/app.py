import streamlit as st

import api_client

st.set_page_config(page_title="Facility Incident Assistant", page_icon="🛠️", layout="centered")
st.title("🛠️ Facility & Incident Assistant")
st.caption("Report facility issues or manage incidents in plain English. Use the Dashboard page to browse records.")

with st.sidebar:
    st.subheader("Try saying")
    st.markdown(
        "- *The AC in Block B 2nd floor is not working*\n"
        "- *Water leaking from the ceiling in the cafeteria*\n"
        "- *Show all high priority open incidents*\n"
        "- *What is the status of INC-0001?*\n"
        "- *Mark INC-0001 as resolved*"
    )
    if st.button("Clear chat"):
        st.session_state.messages = []
        st.rerun()

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("actions"):
            with st.expander("Actions performed"):
                st.json(msg["actions"])

if prompt := st.chat_input("Describe an issue or ask about an incident..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                result = api_client.chat(st.session_state.messages)
                reply, actions = result["reply"], result.get("actions", [])
            except Exception as exc:
                reply, actions = f"Sorry, something went wrong: {exc}", []
        st.markdown(reply)
        if actions:
            with st.expander("Actions performed"):
                st.json(actions)

    st.session_state.messages.append({"role": "assistant", "content": reply, "actions": actions})
