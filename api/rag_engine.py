"""
RAG Engine for Auto Engineering AI
Handles document loading, chunking, embedding, and retrieval
Supports multiple LLM providers: Groq (free), Gemini, OpenRouter
"""

import os
import json
from pathlib import Path
from typing import List, Dict, Optional
import chromadb
from chromadb.utils import embedding_functions
import requests

# Configuration
DOCS_FOLDER = Path(__file__).parent.parent / "auto_docs"
CHROMA_PATH = Path(__file__).parent.parent / "chroma_db"
COLLECTION_NAME = "auto_engineering"


class RAGEngine:
    def __init__(self, api_key: str, provider: str = "groq"):
        """
        Initialize the RAG engine

        Args:
            api_key: API key for the LLM provider
            provider: One of "groq", "gemini", "openrouter"
        """
        self.api_key = api_key
        self.provider = provider.lower()
        self._setup_vector_db()

    def _setup_vector_db(self):
        """Initialize ChromaDB with sentence-transformer embeddings"""
        self.chroma_client = chromadb.PersistentClient(path=str(CHROMA_PATH))

        # Use sentence-transformers for embeddings (runs locally, no API needed)
        self.embedding_func = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )

        self.collection = self.chroma_client.get_or_create_collection(
            name=COLLECTION_NAME,
            embedding_function=self.embedding_func
        )

    def _call_groq(self, prompt: str) -> str:
        """Call Groq API (free, very fast)"""
        url = "https://api.groq.com/openai/v1/chat/completions"

        data = {
            "model": "llama-3.3-70b-versatile",  # Free, powerful model
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7,
            "max_tokens": 2048
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        response = requests.post(url, json=data, headers=headers, timeout=60)
        response.raise_for_status()
        result = response.json()
        return result["choices"][0]["message"]["content"]

    def _call_gemini(self, prompt: str) -> str:
        """Call Google Gemini API"""
        import google.generativeai as genai
        genai.configure(api_key=self.api_key)
        model = genai.GenerativeModel("gemini-2.0-flash")
        response = model.generate_content(prompt)
        return response.text

    def _call_openrouter(self, prompt: str) -> str:
        """Call OpenRouter API (many free models available)"""
        url = "https://openrouter.ai/api/v1/chat/completions"

        data = {
            "model": "meta-llama/llama-3.2-3b-instruct:free",  # Free model
            "messages": [
                {"role": "user", "content": prompt}
            ]
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:5002",
            "X-Title": "Auto Engineering AI"
        }

        response = requests.post(url, json=data, headers=headers, timeout=60)
        response.raise_for_status()
        result = response.json()
        return result["choices"][0]["message"]["content"]

    def _generate_response(self, prompt: str) -> str:
        """Generate response using configured provider"""
        try:
            if self.provider == "groq":
                return self._call_groq(prompt)
            elif self.provider == "gemini":
                return self._call_gemini(prompt)
            elif self.provider == "openrouter":
                return self._call_openrouter(prompt)
            else:
                return f"Unknown provider: {self.provider}"
        except requests.exceptions.HTTPError as e:
            return f"API Error ({e.response.status_code}): {e.response.text}"
        except Exception as e:
            return f"Error generating response: {str(e)}"

    def load_documents(self) -> List[Dict]:
        """Load all text and PDF files from the docs folder"""
        documents = []

        if not DOCS_FOLDER.exists():
            DOCS_FOLDER.mkdir(parents=True)
            return documents

        for file_path in DOCS_FOLDER.glob("**/*"):
            if file_path.suffix.lower() == ".txt":
                try:
                    text = file_path.read_text(encoding="utf-8")
                    documents.append({
                        "text": text,
                        "source": file_path.name
                    })
                except Exception as e:
                    print(f"Error reading {file_path}: {e}")

            elif file_path.suffix.lower() == ".pdf":
                try:
                    from PyPDF2 import PdfReader
                    reader = PdfReader(str(file_path))
                    text = "\n".join(
                        page.extract_text() or ""
                        for page in reader.pages
                    )
                    documents.append({
                        "text": text,
                        "source": file_path.name
                    })
                except Exception as e:
                    print(f"Error reading PDF {file_path}: {e}")

        return documents

    def chunk_text(self, text: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
        """Split text into overlapping chunks"""
        chunks = []
        start = 0

        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]

            # Try to break at sentence boundary
            if end < len(text):
                last_period = chunk.rfind('. ')
                if last_period > chunk_size // 2:
                    chunk = chunk[:last_period + 1]
                    end = start + last_period + 1

            chunks.append(chunk.strip())
            start = end - overlap

        return [c for c in chunks if c]  # Remove empty chunks

    def index_documents(self, force_reindex: bool = False) -> int:
        """Index all documents into the vector database"""
        # Check if already indexed
        if self.collection.count() > 0 and not force_reindex:
            return self.collection.count()

        # Clear existing if re-indexing
        if force_reindex and self.collection.count() > 0:
            self.chroma_client.delete_collection(COLLECTION_NAME)
            self.collection = self.chroma_client.create_collection(
                name=COLLECTION_NAME,
                embedding_function=self.embedding_func
            )

        documents = self.load_documents()
        if not documents:
            return 0

        all_chunks = []
        all_ids = []
        all_metadata = []

        for doc_idx, doc in enumerate(documents):
            chunks = self.chunk_text(doc["text"])
            for chunk_idx, chunk in enumerate(chunks):
                all_chunks.append(chunk)
                all_ids.append(f"doc{doc_idx}_chunk{chunk_idx}")
                all_metadata.append({"source": doc["source"]})

        if all_chunks:
            # Add in batches to avoid memory issues
            batch_size = 100
            for i in range(0, len(all_chunks), batch_size):
                end_idx = min(i + batch_size, len(all_chunks))
                self.collection.add(
                    documents=all_chunks[i:end_idx],
                    ids=all_ids[i:end_idx],
                    metadatas=all_metadata[i:end_idx]
                )

        return len(all_chunks)

    def query(self, question: str, n_results: int = 5) -> Dict:
        """Query the RAG system and get an answer"""
        # Ensure documents are indexed
        if self.collection.count() == 0:
            self.index_documents()

        if self.collection.count() == 0:
            return {
                "answer": "No documents have been indexed yet. Please add documents to the auto_docs folder.",
                "sources": [],
                "context_used": False
            }

        # Search for relevant chunks
        results = self.collection.query(
            query_texts=[question],
            n_results=min(n_results, self.collection.count())
        )

        # Build context from retrieved chunks
        context_parts = []
        sources = set()

        for i, doc in enumerate(results["documents"][0]):
            source = results["metadatas"][0][i]["source"]
            sources.add(source)
            context_parts.append(f"[From: {source}]\n{doc}")

        context = "\n\n---\n\n".join(context_parts)

        # Create prompt with system instruction
        prompt = f"""You are an expert Auto Engineering assistant. Your knowledge covers:
- Engine systems (ICE, hybrid, electric)
- Transmission systems (manual, automatic, CVT, DCT)
- Braking systems (disc, drum, ABS, ESC)
- Suspension systems
- Electrical systems (battery, alternator, starter, sensors)
- OBD-II diagnostic codes
- Vehicle maintenance and repair

IMPORTANT RULES:
1. Only answer questions related to automotive engineering, vehicle systems, maintenance, and repair.
2. If asked about unrelated topics (politics, cooking, entertainment, etc.), politely decline and redirect to auto engineering topics.
3. Use the provided context from technical documents when relevant.
4. If the context doesn't contain relevant information, use your general automotive knowledge but mention this.
5. Be specific and technical when appropriate.
6. For diagnostic codes, explain what the code means and common causes.

CONTEXT FROM TECHNICAL DOCUMENTS:
{context}

USER QUESTION: {question}

Please provide a helpful, accurate answer focused on automotive engineering:"""

        # Generate response
        answer = self._generate_response(prompt)

        return {
            "answer": answer,
            "sources": list(sources),
            "context_used": True
        }

    def get_stats(self) -> Dict:
        """Get statistics about the indexed documents"""
        return {
            "total_chunks": self.collection.count(),
            "docs_folder": str(DOCS_FOLDER),
            "collection_name": COLLECTION_NAME,
            "provider": self.provider
        }


# Singleton instance
_engine: Optional[RAGEngine] = None


def get_engine(api_key: str, provider: str = "groq") -> RAGEngine:
    """Get or create the RAG engine singleton"""
    global _engine
    if _engine is None:
        _engine = RAGEngine(api_key, provider)
    return _engine
