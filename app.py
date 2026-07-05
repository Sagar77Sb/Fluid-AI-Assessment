from __future__ import annotations

import json
import os
import uuid
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS

from core.guardrails import validate_question
from core.llm import LLMClient
from core.memory import ConversationMemory
from core.rag import SimpleRAG
from core.tools import BusinessTools
from core.workflow import AssistantWorkflow

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

app = Flask(__name__)
CORS(app)

rag = SimpleRAG(DATA_DIR / "knowledge_base.json")
tools = BusinessTools(DATA_DIR)
memory = ConversationMemory(max_turns=6)
llm = LLMClient()
workflow = AssistantWorkflow(rag=rag, tools=tools, memory=memory, llm=llm)


@app.get("/health")
def health():
    return jsonify(
        {
            "status": "ok",
            "service": "enterprise-ai-assistant-flask",
            "llm_enabled": llm.enabled,
        }
    )


@app.post("/ask")
def ask():
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"error": "Invalid JSON body"}), 400

    question = payload.get("question")
    session_id = payload.get("session_id") or f"session-{uuid.uuid4().hex[:8]}"

    validation = validate_question(question)
    if not validation.ok:
        return (
            jsonify(
                {
                    "error": validation.message,
                    "session_id": session_id,
                    "guardrail_triggered": True,
                }
            ),
            400,
        )

    try:
        result = workflow.run(question=question.strip(), session_id=session_id)
        return jsonify(
            {
                "answer": result.answer,
                "intent": result.intent,
                "action": result.action,
                "action_result": result.action_result,
                "sources": [
                    {
                        "id": item["id"],
                        "title": item["title"],
                        "category": item["category"],
                        "score": item["score"],
                    }
                    for item in result.sources
                ],
                "session_id": session_id,
                "used_llm": result.used_llm,
                "engineering_improvements": [
                    "Request validation and guardrails",
                    "Simple RAG from internal logistics documents",
                    "Tool/API-style business actions",
                    "Fallback response when LLM is unavailable",
                    "Conversation memory by session_id",
                ],
            }
        )
    except Exception as exc:
        return (
            jsonify(
                {
                    "error": "The assistant failed to process the request.",
                    "details": str(exc),
                    "fallback_message": "Please retry with a simpler business question or provide more details.",
                    "session_id": session_id,
                }
            ),
            500,
        )


@app.get("/tickets")
def tickets():
    """Convenience endpoint for demo to show created tickets."""
    ticket_file = DATA_DIR / "tickets.json"
    return jsonify({"tickets": json.loads(ticket_file.read_text(encoding="utf-8"))})


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=True)
