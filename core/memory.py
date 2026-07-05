from __future__ import annotations

from collections import defaultdict, deque
from typing import Deque, Dict, List


class ConversationMemory:
    """Small in-memory conversation history for demo purposes."""

    def __init__(self, max_turns: int = 6) -> None:
        self.max_turns = max_turns
        self._store: Dict[str, Deque[dict]] = defaultdict(lambda: deque(maxlen=max_turns))

    def add_turn(self, session_id: str, question: str, answer: str, intent: str) -> None:
        self._store[session_id].append(
            {
                "question": question,
                "answer": answer,
                "intent": intent,
            }
        )

    def get_history(self, session_id: str) -> List[dict]:
        return list(self._store.get(session_id, []))

    def build_context(self, session_id: str) -> str:
        history = self.get_history(session_id)
        if not history:
            return "No previous conversation."

        lines = []
        for idx, item in enumerate(history[-3:], start=1):
            lines.append(f"Turn {idx} Question: {item['question']}")
            lines.append(f"Turn {idx} Answer: {item['answer']}")
        return "\n".join(lines)
