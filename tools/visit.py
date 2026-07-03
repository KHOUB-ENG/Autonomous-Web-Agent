"""
visit.py — the agent's "read a web page" tool (the deep reader).

Fetches a URL and returns clean, readable text with the markup, scripts, and
navigation stripped out — so the model reads content, not HTML noise. Used when
a search snippet isn't enough and the agent needs the full page.
"""

import httpx
from bs4 import BeautifulSoup
from loguru import logger

_MAX_CHARS = 8000  # keep the returned text within a sensible prompt budget
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    )
}


def clean_html(html: str, max_chars: int = _MAX_CHARS) -> str:
    """Strip a raw HTML string down to readable text.

    Pure function (no network) so it can be unit-tested directly.
    """
    soup = BeautifulSoup(html, "html.parser")

    # Remove non-content elements entirely.
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()

    # Normalise whitespace: strip each line, split runs of spaces, drop blanks.
    lines = (line.strip() for line in soup.get_text().splitlines())
    chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
    text = "\n".join(chunk for chunk in chunks if chunk)

    if len(text) > max_chars:
        text = text[:max_chars] + "... [TRUNCATED]"
    return text


async def visit_page(url: str) -> str:
    """Fetch ``url`` and return its readable text (or an error message)."""
    logger.info(f"Visiting URL: {url}")
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=10.0) as client:
            response = await client.get(url, headers=_HEADERS)
            response.raise_for_status()
        text = clean_html(response.text)
        logger.success(f"Scraped {len(text)} characters from {url}")
        return text
    except Exception as exc:  # noqa: BLE001 — hand the error back to the agent
        logger.error(f"Failed to visit {url}: {exc}")
        return f"Error visiting page: {exc}"
