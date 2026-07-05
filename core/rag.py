from __future__ import annotations

import json
import re
from pathlib import Path
from typing import List


TOKEN_RE = re.compile(r"[a-zA-Z0-9]+")
STOPWORDS = {
    "the", "is", "a", "an", "and", "or", "to", "for", "of", "in", "on", "with", "what", "how", "tell", "me",
    "please", "can", "you", "i", "we", "our", "about", "do", "does", "should", "be"
}


def tokenize(text: str) -> set[str]:
    tokens = {m.group(0).lower() for m in TOKEN_RE.finditer(text)}
    return {t for t in tokens if t not in STOPWORDS and len(t) > 1}


class SimpleRAG:
    """A lightweight keyword RAG engine for a 60-minute build challenge.

    In production, this class can be replaced by Qdrant, FAISS, Pinecone,
    pgvector, or any enterprise vector database.
    """

    def __init__(self, kb_path: str | Path) -> None:
        self.kb_path = Path(kb_path)
        self.documents = json.loads(self.kb_path.read_text(encoding="utf-8"))
        for doc in self.documents:
            doc["_tokens"] = tokenize(f"{doc.get('title', '')} {doc.get('category', '')} {doc.get('content', '')}")

    def retrieve(self, question: str, top_k: int = 2) -> List[dict]:
        query_tokens = tokenize(question)
        scored = []
        for doc in self.documents:
            overlap = len(query_tokens.intersection(doc["_tokens"]))
            if overlap > 0:
                scored.append((overlap, doc))

        scored.sort(key=lambda item: item[0], reverse=True)
        results = []
        for score, doc in scored[:top_k]:
            results.append(
                {
                    "id": doc["id"],
                    "title": doc["title"],
                    "category": doc["category"],
                    "content": doc["content"],
                    "score": score,
                }
            )
        return results

    @staticmethod
    def context_text(results: List[dict]) -> str:
        if not results:
            return "No relevant internal knowledge found."
        return "\n\n".join([f"[{r['id']}] {r['title']}: {r['content']}" for r in results])
