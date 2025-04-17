import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from flask import Flask, request, jsonify
from end_conversation.end_conversation_agent import run_conversation_agent
from flask_cors import CORS

app = Flask(__name__)
CORS(app)  

# 💬 *Chat Endpoint*
@app.route('/chat', methods=['POST'])
def chat():
    data = request.json
    user_input = data.get('message', '')
    session_id = data.get('session_id', 'default')

    try:
        # Process the input through the conversation agent
        response = run_conversation_agent(user_input, session_id)
        return jsonify({'response': response})
    except Exception as e:
        print(f"Error: {e}")
        return jsonify({'response': 'An error occurred while processing your request.'}), 500

# 🚦 *Health Check Endpoint*
@app.route('/health', methods=['GET'])
def health_check():
    return "API is running!"

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)