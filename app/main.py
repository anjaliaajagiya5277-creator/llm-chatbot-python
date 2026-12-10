"""FastAPI routes for the Gemini chatbot."""

from functools import lru_cache
from pathlib import Path
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator

from app.chatbot import Chatbot
from app.config import get_settings
from app.memory import ConversationMemory

app = FastAPI(title="LLM Chatbot API", version="1.0.0", description="A Gemini-powered chatbot with in-memory session context.")
memory = ConversationMemory(max_messages=get_settings().max_history_messages)


@lru_cache
def get_chatbot() -> Chatbot:
    settings = get_settings()
    try:
        return Chatbot(settings.gemini_api_key, settings.gemini_model)
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: str | None = Field(default=None, min_length=1, max_length=128)

    @field_validator("message", mode="before")
    @classmethod
    def strip_message(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class ChatResponse(BaseModel):
    session_id: str
    response: str


class ResetRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=128)


@app.get("/ui", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.get("/")
def root() -> dict[str, str]:
    return {"status": "ok", "name": "LLM Chatbot API", "docs": "/docs", "ui": "/ui", "health": "/health"}


@app.get("/api")
def api_info() -> dict[str, str]:
    return {"name": "LLM Chatbot API", "docs": "/docs", "ui": "/ui", "health": "/health"}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, chatbot: Chatbot = Depends(get_chatbot)) -> ChatResponse:
    session_id = request.session_id or str(uuid4())
    try:
        answer = chatbot.reply(request.message, memory.get(session_id))
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail="The language model request failed. Please try again.") from exc
    memory.append_exchange(session_id, request.message.strip(), answer)
    return ChatResponse(session_id=session_id, response=answer)


@app.post("/reset")
def reset(request: ResetRequest) -> dict[str, str]:
    memory.reset(request.session_id)
    return {"status": "reset", "session_id": request.session_id}


@app.get("/history/{session_id}")
def get_history(session_id: str) -> dict[str, object]:
    """Return recent turns for a browser session so the UI can restore the transcript."""
    return {"session_id": session_id, "messages": memory.get(session_id)}
