import streamlit as st
import requests
from streamlit_chat import message

# 💬 *Streamlit Chat Interface*
st.set_page_config(page_title="End Conversation Assistant", page_icon="🤖")

st.title("🤖 End Conversation Assistant")
st.write("Chat with the AI assistant below:")

# 🧠 *Initialize Conversation History*
if "messages" not in st.session_state:
    st.session_state.messages = []

# 💬 *Display Chat History*
for i, msg in enumerate(st.session_state.messages):
    message(msg["content"], is_user=(msg["role"] == "user"), key=f"{msg['role']}_{i}")

# 💬 *User Input*
if user_input := st.chat_input("Type your message here..."):
    # Store User Input
    st.session_state.messages.append({"role": "user", "content": user_input})

    # Display User Input Immediately
    message(user_input, is_user=True)

    try:
        # Send request to backend
        response = requests.post(
            "http://localhost:5001/chat",
            json={"message": user_input, "session_id": "default"}
        )

        if response.status_code == 200:
            assistant_response = response.json().get("response", "No response from assistant.")
            
            # Store and Display Assistant Response Immediately
            st.session_state.messages.append({"role": "assistant", "content": assistant_response})
            message(assistant_response, is_user=False)

            # Redirect if AI decides conversation should end
            # if "have a great day" in assistant_response.lower():
            #     redirect_url = "the_url_you_want_to_redirect.com"
            #     st.markdown(f'<meta http-equiv="refresh" content="0; url={redirect_url}" />', unsafe_allow_html=True)

        else:
            st.error("Failed to get a response from the assistant. Please try again.")

    except requests.exceptions.RequestException as e:
        st.error(f"Error connecting to the backend: {e}")
    except Exception as e:
        st.error(f"Unexpected error: {e}")
