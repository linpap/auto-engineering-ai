"""
Flask API for Auto Engineering RAG System
Supports multiple LLM providers: Groq (free), Gemini, OpenRouter
"""

import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from rag_engine import get_engine, RAGEngine

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend

# Get configuration from environment
# Priority: GROQ_API_KEY > GEMINI_API_KEY > OPENROUTER_API_KEY
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

# Determine which provider to use
if GROQ_API_KEY:
    API_KEY = GROQ_API_KEY
    PROVIDER = "groq"
    print("Using Groq (Llama 3.3 70B) - Free & Fast!")
elif GEMINI_API_KEY:
    API_KEY = GEMINI_API_KEY
    PROVIDER = "gemini"
    print("Using Google Gemini")
elif OPENROUTER_API_KEY:
    API_KEY = OPENROUTER_API_KEY
    PROVIDER = "openrouter"
    print("Using OpenRouter")
else:
    API_KEY = None
    PROVIDER = None
    print("WARNING: No API key configured!")
    print("Set one of: GROQ_API_KEY, GEMINI_API_KEY, or OPENROUTER_API_KEY")


def get_rag_engine() -> RAGEngine:
    """Get the RAG engine instance"""
    if not API_KEY:
        raise ValueError("No API key configured. Set GROQ_API_KEY, GEMINI_API_KEY, or OPENROUTER_API_KEY")
    return get_engine(API_KEY, PROVIDER)


@app.route("/", methods=["GET"])
def home():
    """Health check endpoint"""
    return jsonify({
        "status": "ok",
        "service": "Auto Engineering AI",
        "version": "1.0.0",
        "provider": PROVIDER
    })


@app.route("/api/chat", methods=["POST"])
def chat():
    """Main chat endpoint for asking questions"""
    try:
        data = request.get_json()

        if not data or "question" not in data:
            return jsonify({
                "error": "Missing 'question' in request body"
            }), 400

        question = data["question"].strip()

        if not question:
            return jsonify({
                "error": "Question cannot be empty"
            }), 400

        # Get answer from RAG engine
        engine = get_rag_engine()
        result = engine.query(question)

        return jsonify({
            "answer": result["answer"],
            "sources": result["sources"],
            "success": True
        })

    except ValueError as e:
        return jsonify({
            "error": str(e),
            "success": False
        }), 500

    except Exception as e:
        return jsonify({
            "error": f"Internal server error: {str(e)}",
            "success": False
        }), 500


@app.route("/api/index", methods=["POST"])
def index_documents():
    """Endpoint to trigger document re-indexing"""
    try:
        data = request.get_json() or {}
        force = data.get("force", False)

        engine = get_rag_engine()
        count = engine.index_documents(force_reindex=force)

        return jsonify({
            "message": f"Indexed {count} chunks",
            "chunks": count,
            "success": True
        })

    except Exception as e:
        return jsonify({
            "error": str(e),
            "success": False
        }), 500


@app.route("/api/stats", methods=["GET"])
def get_stats():
    """Get system statistics"""
    try:
        engine = get_rag_engine()
        stats = engine.get_stats()

        return jsonify({
            **stats,
            "success": True
        })

    except Exception as e:
        return jsonify({
            "error": str(e),
            "success": False
        }), 500


@app.route("/api/health", methods=["GET"])
def health():
    """Detailed health check"""
    try:
        engine = get_rag_engine()
        stats = engine.get_stats()

        return jsonify({
            "status": "healthy",
            "provider": PROVIDER,
            "api_configured": bool(API_KEY),
            "indexed_chunks": stats["total_chunks"],
            "success": True
        })

    except Exception as e:
        return jsonify({
            "status": "unhealthy",
            "error": str(e),
            "success": False
        }), 500


if __name__ == "__main__":
    # Index documents on startup
    if API_KEY:
        print(f"Initializing RAG engine with {PROVIDER}...")
        engine = get_rag_engine()
        count = engine.index_documents()
        print(f"Indexed {count} chunks from documents")

    # Run the Flask app
    app.run(host="0.0.0.0", port=5002, debug=True)
