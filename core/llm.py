from __future__ import annotations

import os
from typing import Optional


class LLMClient:
    """Optional Gemini client with a reliable fallback.

    The application is intentionally functional even without a Gemini key,
    which makes the demo predictable during interviews or screen sharing.
    """

    def __init__(self) -> None:
        self.api_key = os.getenv("GEMINI_API_KEY", "").strip()
        self.model_name = os.getenv("GEMINI_MODEL", "gemini-1.5-flash").strip()
        self._model = None

        if self.api_key:
            try:
                import google.generativeai as genai

                genai.configure(api_key=self.api_key)
                self._model = genai.GenerativeModel(self.model_name)
            except Exception:
                self._model = None

    @property
    def enabled(self) -> bool:
        return self._model is not None

    def generate(self, prompt: str) -> Optional[str]:
        if not self._model:
            return None
        try:
            response = self._model.generate_content(prompt)
            text = getattr(response, "text", None)
            if text:
                return text.strip()
        except Exception:
            return None
        return None
