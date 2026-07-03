"""
cli.py — interactive command-line chat with the agent.

Run it directly:
    python cli.py

Keeps a single conversation history for the session so the agent has context.
Type 'exit' or 'q' to quit.
"""

import asyncio

from loguru import logger

from agent import run_agent


async def main() -> None:
    print("--- Autonomous Web Agent (search · read · write · see) ---")
    history = []  # one shared conversation for the whole session

    while True:
        try:
            query = input("\n[you] ")
        except (EOFError, KeyboardInterrupt):
            break
        if query.strip().lower() in {"exit", "q", "quit"}:
            break
        if not query.strip():
            continue

        try:
            answer = await run_agent(query, history)
            print(f"\n[agent] {answer}")
        except Exception as exc:  # noqa: BLE001 — keep the REPL alive on errors
            logger.error(f"Agent error: {exc}")

    print("Goodbye!")


if __name__ == "__main__":
    asyncio.run(main())
