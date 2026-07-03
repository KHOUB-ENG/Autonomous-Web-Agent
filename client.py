"""
client.py — a tiny terminal client for the REST API in server.py.

Start the server first (`python server.py`), then run this:
    python client.py

It keeps the `session_id` returned by the server, so the agent remembers the
whole conversation across requests.
"""

import time

import httpx

SERVER_URL = "http://127.0.0.1:8000/ask"


def run_client() -> None:
    print(f"--- Remote Agent Client (connecting to {SERVER_URL}) ---")
    session_id = None

    while True:
        user_input = input("\n[you] ")
        if user_input.strip().lower() in {"exit", "q", "quit"}:
            break

        payload = {"query": user_input, "session_id": session_id}
        try:
            print("thinking...", end="", flush=True)
            start = time.time()
            response = httpx.post(SERVER_URL, json=payload, timeout=120.0)
            print(f" ({time.time() - start:.1f}s)")

            if response.status_code == 200:
                data = response.json()
                session_id = data["session_id"]  # reuse it so context is kept
                print(f"[agent] {data['response']}")
            else:
                print(f"Error {response.status_code}: {response.text}")
        except Exception as exc:  # noqa: BLE001
            print(f"\nConnection failed: {exc}\nIs server.py running?")


if __name__ == "__main__":
    run_client()
