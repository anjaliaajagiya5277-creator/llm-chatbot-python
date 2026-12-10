"""Gemini API adapter."""

from collections.abc import Sequence
from google import genai
from google.genai import types


class Chatbot:
    def __init__(self, api_key: str, model: str) -> None:
        if not api_key:
            raise ValueError("GEMINI_API_KEY is not configured")
        self._client = genai.Client(api_key=api_key)
        self._model = model

    def reply(self, message: str, history: Sequence[dict[str, str]]) -> str:
        contents = [types.Content(role="user" if item["role"] == "user" else "model", parts=[types.Part(text=item["content"])]) for item in history]
        contents.append(types.Content(role="user", parts=[types.Part(text=message)]))
        response = self._client.models.generate_content(model=self._model, contents=contents)
        answer = response.text
        if not answer:
            raise RuntimeError("The model returned an empty response")
        return answer.strip()
