"""
vision.py — the agent's "look at an image" tool.

Sends a local image to Gemini's multimodal model along with a question, so the
agent can read charts, screenshots, diagrams, or error messages from a picture.
"""

import os

from dotenv import load_dotenv
from google import genai
from loguru import logger
from PIL import Image

_VISION_MODEL = "gemini-2.5-flash"

load_dotenv()
# A dedicated client so the vision tool works standalone (e.g. in tests/imports).
_client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))


async def analyze_image(file_path: str, question: str = "Describe this image in technical detail.") -> str:
    """Analyse the image at ``file_path`` and answer ``question`` about it."""
    if not os.path.exists(file_path):
        return f"Error: '{file_path}' does not exist. Ask the user to place the image in the 'data/' folder."

    try:
        logger.info(f"Analysing image: {file_path}")
        image = Image.open(file_path)
        response = _client.models.generate_content(
            model=_VISION_MODEL,
            contents=[question, image],
        )
        logger.success("Vision analysis complete.")
        return response.text
    except Exception as exc:  # noqa: BLE001
        logger.error(f"Vision failed: {exc}")
        return f"Error processing image: {exc}"
