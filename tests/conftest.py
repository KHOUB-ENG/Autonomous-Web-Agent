"""Shared pytest setup: make the project importable and provide a dummy API key
so importing the agent/tools never requires a real key or network access."""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("GOOGLE_API_KEY", "test-key-not-real")
