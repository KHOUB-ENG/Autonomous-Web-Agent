"""
writer.py — the agent's "write code" tool.

The agent can write a Python script to a sandboxed ``workspace/`` folder, but it
**cannot execute it** — running arbitrary model-generated code is a security risk,
so a human stays in the loop and runs it manually. Writes are also confined to the
workspace: any filename that would escape it (``..``, absolute paths) is rejected.
"""

from pathlib import Path
from typing import Optional

from loguru import logger

WORKSPACE_DIR = (Path(__file__).resolve().parents[1] / "workspace")


def resolve_in_workspace(filename: str) -> Optional[Path]:
    """Resolve ``filename`` inside the workspace, or return None if it escapes it.

    Pure/deterministic so the safety guard can be unit-tested. Rejects parent
    traversal (``..``) and absolute paths (POSIX and Windows).
    """
    workspace = WORKSPACE_DIR.resolve()
    candidate = (workspace / filename).resolve()
    try:
        candidate.relative_to(workspace)
    except ValueError:
        return None  # candidate is outside the workspace
    if candidate == workspace:
        return None  # filename resolved to the folder itself, not a file
    return candidate


async def write_code(code: str, filename: str = "script.py") -> str:
    """Write ``code`` to ``workspace/<filename>`` (never executed)."""
    target = resolve_in_workspace(filename)
    if target is None:
        return "Error: Invalid filename. Files can only be written inside the workspace."

    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        logger.info(f"Writing code to: {target}")
        target.write_text(code, encoding="utf-8")
        return f"SUCCESS: Code saved to workspace/{filename}. The user must review and run it manually."
    except Exception as exc:  # noqa: BLE001
        logger.error(f"Write failed: {exc}")
        return f"Error writing file: {exc}"
