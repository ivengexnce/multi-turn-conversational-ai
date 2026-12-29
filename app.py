import os
import time
import uuid
from flask import Flask, request, jsonify, render_template, make_response
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()

from services.intent_service import IntentService
from services.memory_service import MemoryService
from services.gemini_service import GeminiService

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY') or os.urandom(32).hex()
_allowed_origins = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "*").split(",") if o.strip()]
CORS(app, origins=_allowed_origins)


@app.after_request
def add_security_headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return resp

intent_service = IntentService()
memory_service = MemoryService()
gemini_service = GeminiService()

def get_or_create_session():
    session_id = request.cookies.get("session_id")
    if not session_id:
        session_id = str(uuid.uuid4())
    return session_id

@app.route("/")
def index():
    session_id = get_or_create_session()
    resp = make_response(render_template("index.html"))
    resp.set_cookie("session_id", session_id, max_age=1800, httponly=True)
    return resp

LOCAL_INTENT_RESPONSES = {
    "greeting": "Hello! I'm your Multi-Turn Conversational AI assistant. Ask me anything or test my 30-minute session memory!",
    "farewell": "Goodbye! Your conversation history remains cached for 30 minutes if you return.",
    "help": "I route routine intents locally via TF-IDF + MultinomialNB (<1ms) and escalate complex queries with 10-turn Redis memory to Gemini 1.5 Flash.",
}

@app.route("/chat", methods=["POST"])
def chat():
    start = time.perf_counter()
    session_id = get_or_create_session()
    data = request.get_json() or {}
    user_message = data.get("message", "").strip()

    MAX_MESSAGE_LENGTH = 2000
    if not user_message:
        return jsonify({"error": "Empty message."}), 400
    if len(user_message) > MAX_MESSAGE_LENGTH:
        return jsonify({"error": f"Message exceeds maximum allowed length of {MAX_MESSAGE_LENGTH} characters."}), 400

    # 1. Intent classification layer (O(d) TF-IDF + MultinomialNB)
    intent_result = intent_service.predict(user_message)
    intent_name = intent_result["intent"]
    confidence = intent_result["confidence"]

    # 2. Retrieve conversation memory (last 10 pairs)
    history = memory_service.get_history(session_id)

    # 3. Sub-millisecond local bypass for high-confidence routine intents
    if not intent_result["bypass"] and intent_name in LOCAL_INTENT_RESPONSES and confidence >= 0.60:
        ai_response = LOCAL_INTENT_RESPONSES[intent_name]
        routed_via = "local_intent_classifier"
    else:
        ai_response = gemini_service.generate_response(user_message, history)
        routed_via = "gemini_llm_with_memory"

    # 4. Save to Redis (or TTL fallback) with 30-min TTL
    memory_service.append_message_pair(session_id, user_message, ai_response)

    ttl = memory_service.get_remaining_ttl(session_id)
    latency_ms = round((time.perf_counter() - start) * 1000, 2)

    response = jsonify({
        "response": ai_response,
        "intent": intent_name,
        "confidence": confidence,
        "bypass": intent_result["bypass"],
        "routed_via": routed_via,
        "latency_ms": latency_ms,
        "session_id": session_id,
        "remaining_ttl_seconds": ttl
    })
    response.set_cookie("session_id", session_id, max_age=1800, httponly=True, samesite="Lax", secure=request.is_secure)
    return response

@app.route("/history", methods=["GET"])
def get_history():
    session_id = get_or_create_session()
    history = memory_service.get_history(session_id)
    ttl = memory_service.get_remaining_ttl(session_id)
    return jsonify({
        "session_id": session_id,
        "history": history,
        "remaining_ttl_seconds": ttl
    })

@app.route("/session", methods=["DELETE"])
def clear_session():
    session_id = get_or_create_session()
    memory_service.clear_session(session_id)
    return jsonify({"status": "cleared", "session_id": session_id})

@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "healthy",
        "redis_connected": memory_service.r is not None
    })

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")
