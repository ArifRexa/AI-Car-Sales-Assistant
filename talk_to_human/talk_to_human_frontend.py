import streamlit as st
import requests
import time
from datetime import datetime
import pandas as pd

# Backend API URL
BACKEND_URL = "http://localhost:5000/chat"  # Change if deploying remotely

# 🔄 Initialize session state variables
if "session_id" not in st.session_state:
    st.session_state.session_id = "user_" + str(hash(str(datetime.now())))  # Unique session ID

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []  # Store conversation history

# 🎨 Page Configuration
st.set_page_config(page_title="Office Contact Assistant", page_icon="📞")

# 🎨 Apply ChatGPT-like UI
st.markdown(
    """
    <style>
    body {background-color: #f8f9fa;}
    .chat-container {
        max-width: 750px;
        margin: auto;
    }
    .user-message {
        background-color: #0d6efd;
        color: white;
        padding: 10px;
        border-radius: 8px;
        margin: 5px 0;
        text-align: right;
    }
    .assistant-message {
        background-color: #e9ecef;
        color: black;
        padding: 10px;
        border-radius: 8px;
        margin: 5px 0;
        text-align: left;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# 📞 **Title & Description**
st.markdown("<h1 style='text-align: center;'>📞 Office Contact Assistant</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center;'>Need assistance? Chat with our AI-powered assistant to find department contacts & schedule calls.</p>", unsafe_allow_html=True)

# 🚀 **Chat Interface**
st.markdown("### 💬 Chat with the Assistant")

# **User Input**
user_input = st.chat_input("Type your message here and press Enter...")

# **Handle User Message**
if user_input:
    # Add user message to chat history
    st.session_state.chat_history.append({"role": "user", "message": user_input})

    # Display loading animation
    with st.spinner("Thinking..."):
        response = requests.post(
            BACKEND_URL,
            json={"session_id": st.session_state.session_id, "user_input": user_input},
        )

    if response.status_code == 200:
        assistant_reply = response.json().get("response", "No response received.")
    else:
        assistant_reply = "⚠️ Error: Unable to process request."

    # Add assistant response to chat history
    st.session_state.chat_history.append({"role": "assistant", "message": assistant_reply})

# **Display Chat History**
st.markdown("<div class='chat-container'>", unsafe_allow_html=True)
for chat in st.session_state.chat_history:
    if chat["role"] == "user":
        st.markdown(f"<div class='user-message'>{chat['message']}</div>", unsafe_allow_html=True)
    else:
        st.markdown(f"<div class='assistant-message'>{chat['message']}</div>", unsafe_allow_html=True)
st.markdown("</div>", unsafe_allow_html=True)

