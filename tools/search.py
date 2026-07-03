"""
search.py — the agent's "search the web" tool.

Uses DuckDuckGo (via the `ddgs` library) to fetch result snippets. The library
call is synchronous, so we run it in a worker thread to keep the async agent
loop responsive.
"""

import asyncio
from typing import List, Dict

from ddgs import DDGS
from loguru import logger


def _search_sync(query: str, max_results: int) -> List[Dict]:
    """Blocking DuckDuckGo search; returns a list of result dicts (empty on error)."""
    try:
        with DDGS() as ddgs:
            return list(ddgs.text(query, max_results=max_results)) or []
    except Exception as exc:  # noqa: BLE001 — return empty so the agent can recover
        logger.error(f"Search error: {exc}")
        return []


async def search_web(query: str, max_results: int = 5) -> List[Dict]:
    """Search the web for ``query`` and return up to ``max_results`` snippets."""
    logger.info(f"Searching for: '{query}'")
    results = await asyncio.to_thread(_search_sync, query, max_results)
    if results:
        logger.success(f"Found {len(results)} result(s) for '{query}'")
    else:
        logger.warning(f"No results for '{query}'")
    return results
