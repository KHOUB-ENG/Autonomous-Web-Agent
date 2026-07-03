# Autonomous Web Agent

[![CI](https://github.com/KHOUB-ENG/web-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/KHOUB-ENG/web-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)

An **autonomous agent** built on Google Gemini **function-calling**. You give it a task in
plain English; it decides which tools to use — searching the web, reading pages, analysing
images, or writing code — runs them, feeds the results back to itself, and repeats until it
can answer. It runs as an interactive CLI **or** as a REST API.

> ### 📚 About this project — a learning project
> I'm an **Aerospace Engineering student** exploring AI in my own time, not a professional ML
> engineer. I built this to understand **how AI "agents" actually work** — how a language model
> can be given *tools* and left to decide, step by step, how to use them (the loop behind things
> like ChatGPT's browsing and code tools). I wrote the tool-calling loop, the toolkit, and the
> API myself so the mechanics weren't a black box. It's a learning project, so it favours
> clarity over completeness.

## What it can do

The agent has four tools ("hands"):

| Tool | What it does |
|------|--------------|
| 🔎 `search_web` | Search the web (DuckDuckGo) for real-time information |
| 📄 `visit_page` | Fetch a URL and read its clean text (the "deep reader") |
| ✍️ `write_code` | Write a Python script to a sandboxed `workspace/` (it does **not** run it) |
| 👁️ `analyze_image` | Look at a local image and answer questions about it (multimodal) |

The model chooses which to call, and in what order, on its own.

## How the agent loop works

```mermaid
flowchart TD
    U([User task]) --> M{Gemini<br/>decides}
    M -->|wants a tool| T[Run tool:<br/>search / visit / write / vision]
    T --> R[Feed result back into the conversation]
    R --> M
    M -->|no tool needed| A([Final answer])
```

The whole loop lives in [`agent.py`](agent.py): send the conversation to Gemini, run any tools
it asks for, append the results, and repeat — capped at a few turns so it can't loop forever.
The same core is driven by both the CLI ([`cli.py`](cli.py)) and the REST API
([`server.py`](server.py)).

## Quick start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Add your API key (free from https://aistudio.google.com/apikey)
cp .env.example .env      # then edit .env and paste your key

# 3a. Talk to it in the terminal
python cli.py

# 3b. ...or run it as a web API
python server.py          # serves http://127.0.0.1:8000
python client.py          # a simple terminal client for the API
```

Call the API directly with `curl`:

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the total revenue in data/sample_chart.png?"}'
# -> {"response": "...", "session_id": "abc123..."}
```

Send that `session_id` back on the next request and the agent remembers the conversation.
Interactive API docs are available at `http://127.0.0.1:8000/docs` (FastAPI/Swagger).

## Example (real run)

```
[you] Look at data/sample_chart.png and tell me the total revenue across all four quarters.

  Turn 1: model called 'analyze_image'
  Analysing image: data/sample_chart.png

[agent] The total revenue across all four quarters is $223k.
```

The agent recognised the task needed *vision*, called the `analyze_image` tool on the bundled
sample chart (Q1 $42k + Q2 $58k + Q3 $50k + Q4 $73k), and did the arithmetic — all on its own.

## Safety notes

This is an autonomous agent, so it's built to be cautious by default:
- **It never executes code.** `write_code` only *writes* a script to `workspace/`; a human
  reviews and runs it. Running model-generated code automatically is a real security risk.
- **Writes are sandboxed.** Filenames that try to escape the workspace (`..`, absolute paths)
  are rejected — see the guard in [`tools/writer.py`](tools/writer.py) and its tests.
- **Rate limits are handled** with exponential backoff so a free-tier key doesn't crash a run.

## Testing

```bash
pip install pytest
pytest
```

Tests cover the parts that are pure logic — the sandbox path guard, the HTML-to-text cleaner,
and the toolkit wiring — and run in CI on Python 3.11 and 3.12. No API key or network needed.

## Project layout

```
agent.py       the agent core: toolkit + the tool-calling loop
cli.py         interactive terminal chat
server.py      FastAPI REST API (with per-session memory)
client.py      a small client for the REST API
tools/         search.py · visit.py · writer.py · vision.py
data/          a sample image for the vision demo
workspace/     where the agent writes code (git-ignored)
tests/         pytest suite
```

## Limitations & next steps

A learning project, so plenty is left simple. If I took it further I'd:
- persist sessions (a database/cache instead of an in-memory dict);
- add optional **sandboxed** code execution (e.g. a container) so it can check its own work;
- stream responses and tool steps to the client instead of waiting for the final answer;
- add more tools and let the model plan longer multi-step tasks.

## Tech stack

**Python** · **Google Gemini** (`gemini-2.5-flash`, function-calling + vision) ·
**FastAPI** + **Uvicorn** · **httpx** · **BeautifulSoup** · **ddgs** (DuckDuckGo) ·
**Pillow** · **loguru** · **pytest**

## License

MIT — see [LICENSE](LICENSE).
