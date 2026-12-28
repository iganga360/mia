# Getting Started

Run **Mia** in under a minute with zero API keys required.

```bash
git clone https://github.com/iganga360/mia.git
cd mia
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

mia init
mia chat
mia serve   # Web Command Center HUD at http://127.0.0.1:8765
mia mcp     # JSON-RPC 2.0 MCP server over stdio
```

## Optional Frontier / Local Models

Copy `.env.example` to `.env` and set `MIA_LLM_PROVIDER` to `local` (default), `gemini`, `nvidia`, `openai`, `ollama`, or `anthropic`.
