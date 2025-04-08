import streamlit as st
import requests

# --- Backend API Endpoint ---
API_URL = "http://localhost:8000/api/v1/chat/"  # Change this if deployed

# --- Page Config ---
st.set_page_config(page_title="Multi-Agent Chat", page_icon="🤖", layout="centered")

# --- Authentication ---
st.sidebar.title("🔐Authentication")
auth_token = st.sidebar.text_input("Enter your Bearer token:", type="password")

if not auth_token:
    st.warning("⚠️Please enter your token in the sidebar to start chatting.")
    st.stop()

# --- Session State ---
if "messages" not in st.session_state:
    st.session_state.messages = []

# --- Display Previous Messages ---
st.title("🤖Multi-Agent Chat Assistant")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# --- Chat Input ---
user_input = st.chat_input("Type your message...")

if user_input:
    # Append user message to session state
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    # Send message to Django backend
    headers = {
        "Authorization": f"Bearer {auth_token}",
        "Content-Type": "application/json"
    }
    payload = {"message": user_input}

    try:
        response = requests.post(API_URL, headers=headers, json=payload)
        if response.status_code == 200:
            reply = response.json().get("response", "🤖No response from backend.")
        elif response.status_code == 401:
            reply = "❌Unauthorized. Please check your token."
        else:
            reply = f"⚠️Error {response.status_code}: {response.text}"
    except Exception as e:
        reply = f"⚠️Request failed: {e}"

    # Append assistant message
    st.session_state.messages.append({"role": "assistant", "content": reply})
    with st.chat_message("assistant"):
        st.markdown(reply)
