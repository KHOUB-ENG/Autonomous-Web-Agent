"""
agent.py — the autonomous agent core.

This is the "brain": it defines the toolkit the model can call, then runs the
agent loop — ask Gemini what to do, run any tools it requests, feed the results
back, and repeat until it produces a final answer (or hits the turn limit).

It's deliberately free of any interface code (no input()/print()), so it can be
driven by both the CLI (`cli.py`) and the REST API (`server.py`).
"""

import asyncio
import os
import time
from typing import Awaitable, Callable, Dict, List

from dotenv import load_dotenv
from google import genai
from google.genai import types
from loguru import logger

from tools.search import search_web
from tools.visit import visit_page
from tools.vision import analyze_image
from tools.writer import write_code

# --- Configuration -----------------------------------------------------------
MODEL = "gemini-2.5-flash"
MAX_TURNS = 5            # cap tool-calling rounds so the agent can't loop forever
COOLDOWN_SECONDS = 2     # small pause between rounds to be gentle on rate limits
MAX_RETRIES = 3

load_dotenv()
_client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

SYSTEM_INSTRUCTION = """You are an autonomous research and coding agent with vision.
- Use search_web / visit_page to find and read information.
- Use analyze_image when the user refers to an image file.
- Use write_code for calculations, plots, or logic tasks — you write scripts but
  CANNOT run them, so tell the user to run the file themselves.
- Prefer clean, commented code and cite what you found."""

# --- Toolkit -----------------------------------------------------------------
# The schema the model sees (what each tool does and its arguments)...
_TOOL_DECLARATIONS = [
    types.FunctionDeclaration(
        name="search_web",
        description="Search the internet for real-time information. Returns snippets and URLs.",
        parameters=types.Schema(
            type="OBJECT",
            properties={"query": types.Schema(type="STRING", description="The search query")},
            required=["query"],
        ),
    ),
    types.FunctionDeclaration(
        name="visit_page",
        description="Visit a URL and read its full text. Use when a search snippet isn't enough.",
        parameters=types.Schema(
            type="OBJECT",
            properties={"url": types.Schema(type="STRING", description="The URL to visit")},
            required=["url"],
        ),
    ),
    types.FunctionDeclaration(
        name="write_code",
        description="Write a Python script to the workspace (not executed). Use for math, plots, logic.",
        parameters=types.Schema(
            type="OBJECT",
            properties={
                "code": types.Schema(type="STRING", description="The Python code to write"),
                "filename": types.Schema(type="STRING", description="Filename, e.g. calc.py"),
            },
            required=["code", "filename"],
        ),
    ),
    types.FunctionDeclaration(
        name="analyze_image",
        description="Analyse a local image file to read charts, screenshots, or diagrams.",
        parameters=types.Schema(
            type="OBJECT",
            properties={
                "file_path": types.Schema(type="STRING", description="Path to the image, e.g. data/chart.png"),
                "question": types.Schema(type="STRING", description="What to look for in the image"),
            },
            required=["file_path"],
        ),
    ),
]

_TOOLKIT = types.Tool(function_declarations=_TOOL_DECLARATIONS)

# ...and the actual functions those names map to.
_TOOL_REGISTRY: Dict[str, Callable[..., Awaitable]] = {
    "search_web": search_web,
    "visit_page": visit_page,
    "write_code": write_code,
    "analyze_image": analyze_image,
}


def _config() -> types.GenerateContentConfig:
    return types.GenerateContentConfig(
        tools=[_TOOLKIT],
        temperature=0,
        system_instruction=SYSTEM_INSTRUCTION,
    )


def _generate_with_retry(contents: List[types.Content]):
    """Call the model, retrying with exponential backoff on rate-limit (429) errors."""
    for attempt in range(MAX_RETRIES):
        try:
            return _client.models.generate_content(model=MODEL, contents=contents, config=_config())
        except Exception as exc:  # noqa: BLE001
            if ("429" in str(exc) or "RESOURCE_EXHAUSTED" in str(exc)) and attempt < MAX_RETRIES - 1:
                wait = 2 ** (attempt + 2)  # 4s, 8s, 16s...
                logger.warning(f"Rate limit hit; sleeping {wait}s (attempt {attempt + 1}/{MAX_RETRIES})...")
                time.sleep(wait)
            else:
                raise
    raise RuntimeError("Max retries exceeded")


async def _run_tool(name: str, args: dict) -> str:
    """Dispatch a single tool call to its function and return the result string."""
    tool = _TOOL_REGISTRY.get(name)
    if tool is None:
        return f"Error: unknown tool '{name}'."
    result = await tool(**dict(args))
    if name == "write_code":
        result = f"{result}\n(Reminder: tell the user the file is ready and ask them to run it.)"
    return result


async def run_agent(user_query: str, chat_history: List[types.Content]) -> str:
    """Run the agent loop for one user query, mutating ``chat_history`` in place.

    Returns the agent's final natural-language answer.
    """
    logger.info(f"User question: {user_query}")
    chat_history.append(types.Content(role="user", parts=[types.Part(text=user_query)]))

    response = _generate_with_retry(chat_history)

    for turn in range(1, MAX_TURNS + 1):
        call_parts = [p for p in response.candidates[0].content.parts if p.function_call]
        if not call_parts:
            break  # the model produced a final answer, not a tool call

        tool_results = []
        for part in call_parts:
            fc = part.function_call
            logger.info(f"Turn {turn}: model called '{fc.name}'")
            result = await _run_tool(fc.name, fc.args)
            tool_results.append(
                types.Part(function_response=types.FunctionResponse(name=fc.name, response={"result": result}))
            )

        chat_history.append(response.candidates[0].content)
        chat_history.append(types.Content(role="function", parts=tool_results))

        if COOLDOWN_SECONDS:
            await asyncio.sleep(COOLDOWN_SECONDS)

        response = _generate_with_retry(chat_history)

    chat_history.append(response.candidates[0].content)
    return response.text
