"""
server.py — a REST API around the agent (FastAPI).

Exposes the agent over HTTP so it can be called from anywhere, not just the CLI.

Conversation memory is kept **server-side**, keyed by ``session_id``: send the id
back on each request and the agent remembers the conversation. Omit it on the
first call and the server creates one and returns it.

    uvicorn server:app --reload         # or: python server.py
"""

import uuid
from typing import Dict, List, Optional

import uvicorn
from fastapi import FastAPI
from google.genai import types
from loguru import logger
from pydantic import BaseModel

from agent import run_agent

app = FastAPI(
    title="Autonomous Web Agent API",
    description="A REST API for a Gemini tool-calling agent (search, read, write, vision).",
    version="1.0",
)

# In-memory conversation store: session_id -> chat history.
# Fine for a demo/single process; a real deployment would use a database or cache.
_SESSIONS: Dict[str, List[types.Content]] = {}


class AskRequest(BaseModel):
    query: str
    session_id: Optional[str] = None  # omit on the first call to start a new session


class AskResponse(BaseModel):
    response: str
    session_id: str


@app.get("/")
def health() -> dict:
    """Health check."""
    return {"status": "online", "active_sessions": len(_SESSIONS)}


@app.post("/ask", response_model=AskResponse)
async def ask(request: AskRequest) -> AskResponse:
    """Ask the agent a question, remembering context per ``session_id``."""
    session_id = request.session_id or uuid.uuid4().hex
    history = _SESSIONS.setdefault(session_id, [])

    logger.info(f"[{session_id[:8]}] {request.query}")
    answer = await run_agent(request.query, history)
    return AskResponse(response=answer, session_id=session_id)


if __name__ == "__main__":
    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=True)
