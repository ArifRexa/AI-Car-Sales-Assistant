from flask import Flask, request, jsonify
from talk_to_human_agent import run_agent_executor

app = Flask(__name__)

@app.route("/", methods=["GET"])
def home():
    return jsonify({"message": "Office Contact Assistant API is running"}), 200

@app.route("/chat", methods=["POST"])
def chat():
    """
    API endpoint to handle user chat requests.
    Expects JSON input: {"session_id": "12345", "user_input": "Hi, I need assistance"}
    """
    try:
        data = request.get_json()

        if not data or "user_input" not in data:
            return jsonify({"error": "Invalid request. Provide 'user_input'."}), 400

        session_id = data.get("session_id", "default")  # Use default session if not provided
        user_input = data["user_input"]

        # Get agent response
        response = run_agent_executor(user_input, session_id)

        return jsonify({"session_id": session_id, "response": response})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
